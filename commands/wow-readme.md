---
description: The one home for how a Ka0s addon README is shaped and checked, against the fetched standard (documentation-§1, read at runtime, cited and never copied). check (the default) reports every rule's findings and writes nothing; apply rewrites the README to fix them, runs the de-AI pass and the addon's commit gate, and commits on the current branch only with commit. The rules: the H1 and the supported-clients sentence, the two-line badge row and its keep-in-sync badges, the description, Screenshots left to the showcase, Usage in feature sub-sections within its word budgets (a counter prints the outline, the configuration line on its own row), How it works, the FAQ and Troubleshooting tables, Reporting a bug's fixed text, the Issues section, Version History left to bump-version, Credits last with the shipped icon sets and no bundled-library inventory, no numbered lists, README-side slash parity, links that resolve, no angle-bracket placeholders, and the de-AI pass. sync-docs runs its procedure for the README part of every sync, and the pre-release check runs its check as a blocker of its own (releasing-§2.B16). Scope is the addon at the cwd, named addons, or all.
argument-hint: [check | apply] [all | <Addon>...] [clients=<value>] [commit]
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, WebFetch, Skill, AskUserQuestion]
---

Check a Ka0s addon's `README.md` against the README rules of the Ka0s WoW Addon Standard, and with
`apply`, rewrite it until it passes. This command is **the one home for how a Ka0s addon README is shaped
and checked** (the owner's ruling of 2026-12-25: "have this README formatter (these changes and all similar
README related instructions) reside in a specific skill for ka0s addon READMEs - sync docs can then refer to
this skill"). Every other command that touches a README either runs this procedure or edits one part of the
README in the shape this command checks.

**The rules live in the standard, not here.** `documentation-§1` is the rule; this spec carries the
procedure: what to read, how to measure, what a finding looks like, and how `apply` fixes it. It names
each check in a few words and never restates the standard's text, its templates or its numbers beyond
those words. Read the budgets, the fixed text, the badge templates and the catch-all names from the
fetched section every run.

`$ARGUMENTS` (free text, every part optional, in any order; matching ignores case):

- **Mode.** `check` (the default) reports and writes nothing. `apply` runs `check`, rewrites `README.md`
  to fix what it found, runs the de-AI pass and the addon's commit gate, then runs `check` again and
  reports what is left.
- **Scope.** Nothing means the repo at the cwd. **Addon folder names** (as the roster writes them, e.g.
  `SearchMaster`) mean those sibling checkouts. **`all`** means every addon in the roster's *In-scope
  addons* table.
- **`clients=<value>`** is the Clients value (`retail+forever`, `retail`, `retail-pending` or `forever`) to use when the
  roster has no row for the addon yet, as for one just scaffolded. A roster row always wins.
- **`orchestrated`** and **`rulings=<file>`** mean a chain is running this command; see *Orchestrated mode* at
  the end.
- **`commit`** (with `apply` only) commits `README.md` on the current branch at the end. Without it nothing
  is staged or committed: Ka0s addon CLAUDE.md files forbid committing unasked. `commit` with `check` is
  refused by name.

Any other word: say which one and stop.

**Run from `sync-docs`.** The WoW overlay of `/dev-copilot:sync-docs` runs this procedure for the README
part of every sync, in `apply` mode, against the repo the sync runs in, with **no commit of its own**: its
findings join the sync's drift inventory under `README.md`, and its report goes into the sync's Step 6
report. Arguments are not parsed then; the sync's repo is the scope.

**Run from `wow-release-checklist`.** Its releasing-§2.B16 (the README passes this check) runs `check`
mode, Steps 0 to 2, read-only, against the documentation-§1 that run already fetched, and lists each
finding with its `file:line` under B16; its fix is `apply`. B13 (doc drift) leaves the README to B16.

## Keep it apart from its neighbors

| Command | Owns |
|---|---|
| `/dev-copilot:sync-docs` | **Facts against the code** in every doc: counts, file paths, schema rows, dead exports, comment citations, the rest of the doc set. Its README part is this procedure. |
| `/dev-copilot:bump-version` | **The `## Version History` row** for a release, and the version strings. This command checks the table's shape and never adds, rewrites or reorders a row. |
| `/dev-copilot:wow-bump-interface` | **Moving the Interface numbers** and the `[wow]` badges with them. This command reports a badge that disagrees with the TOC and, in `apply`, brings the badge to the TOC; it never edits the TOC. |
| `/dev-copilot:wow-screenshot-showcase` | **The hero image line below the badges and the `## Screenshots` section.** The hero is the showcase WebP; an addon published before it still has a GIF there until its next upload, which writes the WebP. This command accepts either, checks that they are where the standard puts them and that their links resolve; it never writes an image line or a caption. |
| `/dev-copilot:wow-revendor-libka0s` | **The `LibKa0s icons:` declaration** and the Credits lines a re-vendor changes. This command checks the Credits against the declaration and, in `apply`, fixes a mismatch the same way; it never edits the declaration. |
| `/dev-copilot:wow-new-addon` | **The first README.** Its `wow-scaffold` step writes it in this shape, and its next step runs this command over it. |
| `/dev-copilot:wow-update-curseforge-project` | **Publishing the merged README** as the CurseForge description. It never edits the README. |
| `/dev-copilot:wow-standards-audit` | **Grading.** The audit flags a README that departs from documentation-§1. This command finds and fixes; it does not grade. |

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no addon and no `all`) — print exactly this and stop: "`/dev-copilot:wow-readme` is for Ka0s WoW addon READMEs; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=wow`, `kind=addon`** — Continue. With no target named, the target is this repo.
- **`profile=wow`, any other kind** (`library`, `standards`, `tooling`) — with a target named, continue against the named sibling checkouts. With none: run on its own, say that this command checks an addon README and takes addon names or `all`, then stop; run from `sync-docs`, use the reduced rule set for that kind (below) against this repo.

### How `kind` changes the rule set

- **`kind=addon`** — every rule below applies. This is the case the rules were written for.
- **`kind=library`** (`LibKa0s`) — the canonical section list binds an addon, so the section order, the
  addon badges, Usage, Reporting a bug, the Issues section, Version History and slash parity are recorded
  **not applicable**. Still applied: no font text (documentation-§1 item 12 holds a Ka0s-owned library's
  root README to it), no numbered lists, links that resolve, no angle-bracket placeholders, the standard
  badge linked where the README carries one, and the de-AI pass.
- **`kind=standards`, `kind=tooling`** (documentation-and-tooling repos, documentation-§8) — only the
  standard badge (linked to the standards repo, if the README carries one; these repos need not) and the de-AI pass.
  Every other rule is **not applicable**.

A rule recorded not applicable is named as such in the report, never left out.

## Scope

With targets named, resolve each as a sibling checkout `../<Folder>` of the repo the command runs in. For
`all`, read the folders from the roster, never from a list you remember:

```sh
roster=../WowAddonStandards/standards/ADDONS.md
sed -n '/^## In-scope addons/,/^## Ka0s-owned/p' "$roster" |
  sed -nE 's/^\| [^|]+ \| `\.\.\/\.\.\/([A-Za-z0-9]+)\/` \|.*/\1/p'
```

A named folder that is not in the roster is refused by name; the rest still run. Run the profile check
above against each target, and skip a target that is not an addon checkout. **More than one target:** check
each in roster order and print one report per addon under its own heading, then a one-line-per-addon
summary table (addon, findings, Usage total, and for `apply` the commit or "not committed"). `apply` edits
and commits each addon in its own repo; a commit never spans two repos.

## Step 0 — Fetch the standard

The rules are **living** and they live in the standards repo. Fetch them rather than working from memory,
and **never write their text into the addon** or into this command's report beyond the words naming each
check.

- **`standards/STANDARDS.md`** — <https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/standards/STANDARDS.md>

Follow its Sections list and fetch these sections whole: **`documentation`** (the subject),
**`anti-patterns`**, **`clients`**, **`toc-file`**, **`testing`**, **`slash-commands`**,
**`debug-logging`**, **`skinning`** and **`library-stack`**. Hard-code only the entry point and discover
each section file by **following the Sections list**. Never hard-code an individual section filename.

The parts this command leans on, as numbered in standard v2.141.0 (re-check each number in the version you
fetched, because numbering can move):

- **documentation-§1:** the README's canonical structure, items 1 to 12 in order, the CurseForge rendering
  rules above the list (angle-bracket placeholders, percent-escapes, numbered lists), the no-logo rule, the
  de-AI pass and what it looks for, and the bundled-library inventory ban. **Item 5** is Usage: the
  sub-sections, their order, the headings that say nothing, prose and short lists, the word budgets and how
  to count them, the restructure rule, the `/<slash> skin` sentence, the closing configuration line and the
  table ban.
- **anti-patterns #58** (a bundled-library inventory), **#77** (a
  README edit without the de-AI pass), **#79** (a logo image) and **#148** (a wall-of-text Usage, the full
  list of Usage shapes that fail).
- **clients-§2:** the Clients value the H1, the `[wow]` badges and the clients sentence say in words.
  **toc-file-§1, §3:** the TOC fields the badges mirror. **testing-§5:** the case inventory behind the
  `[tests]` badge. **slash-commands-§4:** `NS.COMMANDS` as the command list's authority.
  **debug-logging-§14:** the diagnostics dump Reporting a bug names. **skinning:** the skin picker the
  `/<slash> skin` sentence describes. **library-stack-§7:** the icon subset behind the Credits.

**Fetch faithfully.** Use
`curl -fsSL --connect-timeout 10 --max-time 30 --retry 3 --retry-delay 2 "<url>" -o <scratch>/<name>` via Bash, saving to
the session scratchpad (never the repo), and `Read` the saved file.
- A sibling `../WowAddonStandards` checkout may stand in only if it is clean and its HEAD equals
  `git ls-remote origin master`. A checkout with local commits describes a standard nobody else is held to.
- WebFetch is a last-resort fallback, and its output is lossy.
- **If the standard cannot be resolved, stop.** A README checked against a remembered standard is worse
  than none.
- **A standard older than v2.141.0** has no Usage sub-section rule. Run every other rule, record the Usage
  sub-section checks **not evaluated** with the fetched version named, and in `apply` never restructure a
  Usage to a rule the fetched standard does not hold.

Record the version the fetched `STANDARDS.md` names. Every section reference this command writes must exist
in the fetched file.

## Step 1 — Read the addon

Per target, read and keep for the checks:

- `README.md`, whole, and its line ending (`git check-attr text eol -- README.md`). Line numbers in
  findings are this file's.
- Every root `*.toc`: `## Title`, `## Version`, `## Interface` (Retail first, a lone `16xxx` is Forever),
  `## X-Curse-Project-ID` (present means published on CurseForge).
- The roster row: the Clients value (`python3 "<root>/scripts/roster_clients.py" <AddonFolder>`) and the
  Repository column (the Issues section's link). With no row, take the Clients value from `clients=` and the
  repository from the `origin` remote. With neither, record the checks that need it **not evaluated**.
- `docs/test-cases.md`, for the passed and total counts behind the `[tests]` badge. Never regenerate it
  here; a stale inventory is a finding for `/dev-copilot:sync-docs` and the addon's gate.
- The root `CLAUDE.md`'s `LibKa0s icons:` line (the next non-blank line after the provenance line), for the
  Credits, and its green-gate line, for `apply`.
- The slash surface: the slash descriptor's `NS.SLASH` / `NS.SLASH_ALIAS` constants (or the
  `RegisterChatCommand` / `SLASH_` registrations) and the `NS.COMMANDS` table (or the dispatcher table the
  addon uses), each verb with its `file:line`. Skip `libs/`, `Libs/` and `tests/_kit/`.

## Step 2 — The checks

Run every check and record each as `pass`, a list of findings, or `not applicable` (with the reason). A
finding carries `README.md:<line>`, the rule (`documentation-§1` item N, or the paragraph by name, plus the
anti-pattern number where one exists) and what `apply` would do. The words below name each check; the rule
itself is the fetched text.

### Shape of the page

- **Section order** (documentation-§1, the list). The `## ` headings in the list's order, the optional
  sections (Screenshots, FAQ, Troubleshooting, Credits) omitted only when empty. A heading the list does
  not have is a finding: a `## What's new` (or `## Latest release`) section, a `## Testing` section, a
  library section (below), a `## Logo` section.
- **No logo image** (anti-pattern #79): no `media/logos/` image, `<img>`, banner or artwork around the H1.
- **H1** (item 1): `# <Name> (<Clients>)`, the name the TOC `## Title` without its color codes and without
  `Ka0s `, the clients the roster value in the words clients-§2 gives, Retail first.
- **Badge row** (item 2): the badges, their order, their canonical templates (labels, colors, `_` for a
  space, `%2F`), one badge to a line, no blank line inside the block, the `<br>` line in its place, one
  `[wow]` badge per client the roster names, the published-version badge present exactly when the TOC
  carries `## X-Curse-Project-ID`. The hero image line the showcase puts directly below the block is
  allowed there: a WebP, or the GIF of an addon not uploaded since (its next upload writes the WebP).
  - **License, Standard and Tests are links** (item 2, standard v2.151.0): License to the repo's own
    `LICENSE`, Standard to `https://github.com/tusharsaxena/WowAddonStandards`, Tests to the repo's own
    `docs/automated-tests/RESULTS.md`, the two repo files as relative paths. A bare image, another target
    or a full URL to the repo's own file is a finding. The Interface and CurseForge Version badges are not links.
  - **Keep-in-sync** (item 2's MUST DO): each `[wow]` badge shows the version its TOC `## Interface:`
    number encodes, and the `[tests]` badge the passed and total counts of `docs/test-cases.md`.
- **Description** (item 3): one or two paragraphs of what the addon does and why, an optional short
  feature list or summary table, a closing line on how to configure it, then the supported-clients sentence
  as a paragraph of its own closing the description, directly before the first `## ` section, worded as
  item 2's bullet gives it for this Clients value, with the reason sentence for a single-client value.

### Usage (item 5, anti-pattern #148)

Measure first, with this counter, run from the addon root. It counts body words with headings left out,
strips CRLF, and prints one row per part of `## Usage`: the lead (any text between `## Usage` and the first
`###`), each `###` sub-section, then the **configuration line on its own row** with the README line its
paragraph starts on, then the total and any table lines. Lines inside a fenced code block (between two
lines that start with three backticks) count as words but are never read as a `###` heading, a `## `
heading or a table line. The configuration line is the section's last paragraph when it is not the first
paragraph of its part (it follows the last sub-section's body, or the lead's), sits outside any code block,
runs 60 words or fewer and has the configuration line's form: `Settings →`, `AddOns` or the help verb. It
is taken out of its part's count, because item 5 counts it toward the whole section only. The script finds
it by shape, so read the line it names and confirm it is the configuration signpost; if it is not, its part
has its words back and the configuration line is missing.

```sh
awk '
function flush() { if (pl) { lw = pw; ll = pl; lm = pm && !pc; ls = s; lf = pf; lk = pk } pw = 0; pl = 0; pm = 0; pc = 0 }
function finish() { flush(); if (ll && lm && lk > 1 && lw <= 60) { cfg = lw; cl = lf; w[ls] -= lw } u = 0 }
{ sub(/\r$/, ""); fl = /^[`][`][`]/; if (fl) f = !f; inf = f || fl }
!inf && /^## Usage[[:space:]]*$/ { u = 1; n = 1; s = 1; k = 0; name[1] = "(lead, before the first ###)"; next }
u && !inf && /^## / { finish(); next }
!u { next }
!inf && /^### / { flush(); ll = 0; k = 0; s = ++n; name[s] = ""; for (i = 2; i <= NF; i++) name[s] = name[s] (i > 2 ? " " : "") $i; next }
NF == 0 { flush(); next }
!inf && /^[[:space:]]*\|/ { t++ }
{ if (!pl) { pf = NR; pk = ++k } if (inf) pc = 1; pw += NF; pl++; if (/Settings →|AddOns|(^|[[:space:]])help/) pm = 1; w[s] += NF; total += NF }
END {
  if (u) finish()
  if (!n) { print "NO USAGE: README.md has no ## Usage heading"; exit }
  for (j = 1; j <= n; j++) printf "%5d  %s\n", w[j], name[j]
  if (cfg) printf "%5d  (configuration line, README.md:%d)\n", cfg, cl; else print "    -  (configuration line: none found)"
  printf "%5d  total\n", total
  if (t) printf "TABLE: %d table line(s)\n", t
}' README.md
```

Then the checks, each a finding when it fails:

- **Split** — a Usage over the one-block threshold item 5 sets with no `###` sub-section.
- **Budgets** — a sub-section row over its cap, or the total over the section's cap. The targets (the
  "about" figures) are reported beside the caps, never as findings on their own.
- **No lead** — a non-zero lead row when the section has sub-sections: no text sits between `## Usage` and
  the first `###` heading, because the first sub-section is the opening.
- **First-run path first** — the first sub-section is the first-run path item 5 describes; the rest follow
  in the order a new player meets the features.
- **Headings** — each `###` heading a feature name in the addon's own terms, a short noun phrase; none a
  task phrase, a catch-all from item 5's list, numbered or with an emoji; no table of contents at the top of
  the README or the section. Judged by reading the headings against item 5, not by the script.
- **Prose and short lists** — a list only where its items are parallel; no slash-command or settings-page
  table (the `TABLE:` line).
- **The skin sentence** — `/<slash> skin` named with the addon's real slash and what it does, in the
  sub-section about the addon's look (or its test mode and looks), as prose.
- **The configuration line** — present, one sentence, the last line of the section with no heading of its
  own, pointing at the addon's page under the game's Settings and at the help verb in both its short and
  long slash forms.

### The rest of the page

- **How it works** (item 6): present, titled for the domain, player-facing, describing what happens and not
  the code.
- **FAQ and Troubleshooting** (items 7, 8): a Question | Answer table and a Symptom | Fix table;
  Troubleshooting carries the row pointing at Reporting a bug, and no row tells players to paste logs some
  other way.
- **Reporting a bug** (item 9): present, between Troubleshooting and Issues, its body exactly the fixed
  text with the addon's real slash in place of the placeholder: the three bullets and the closing line. No
  destination, no GitHub or issues link, no extra line, never a numbered form.
- **Issues and feature requests** (item 10): present, a short paragraph pointing at the repository's
  `/issues` (the roster's Repository column) as the single source of truth for the backlog.
- **Version History** (item 11): a Version | Date | Highlights table, most recent first, every highlight
  prefixed `- ` and separated by `<br>`. Its top row is the TOC `## Version`; a TOC version with no row is
  reported for `/dev-copilot:bump-version`, never written here.
- **Credits** (item 12): the last section, after Version History; the icon sets the `LibKa0s icons:` line
  ships after the prune credited as item 12 asks (Game-icons a MUST wherever a `gi:` icon ships, each MIT
  set a SHOULD, a voice pack whose license asks for it a MUST), credit by set and never to `LibKa0s`; no
  set credited that does not ship; no font text anywhere in the README; nothing else but genuine external
  credit, and no section at all when there is nothing to credit.
- **No bundled-library inventory** (anti-pattern #58): no library section under any of the names the
  standard lists, and no library roll-call in the description or anywhere else: the Ace3 / LibSharedMedia /
  LibDataBroker / LibDBIcon list, the "nothing else to install" library prose and the `Bundles [LibKa0s] …`
  sentence. The provenance line belongs in the root `CLAUDE.md`; a copy still in the README is reported
  here and moved by `sync-docs`' `claude-rewrite` (or by `wow-revendor-libka0s` at a re-vendor).
- **Screenshots** (item 4): present once the addon is published on CurseForge, its images resolving. A
  missing or stale section is handed to `/dev-copilot:wow-screenshot-showcase`; this command writes no
  image line.

### Rendering, parity and links

- **No numbered lists** (the CurseForge rendering rules): no `1.`, `2.` … list outside fenced code.
- **No angle-bracket placeholders** (the CurseForge rendering rules): CurseForge strips them, backticks
  included. Deliberate HTML the README uses (`<br>`, `<code>`, `<strong>` and the like) and autolinks are
  not placeholders. List the candidates with this, then read each:

  ```sh
  grep -noE '<[^<>]+>' README.md |
    grep -viE ':<(/?(br|code|strong|b|i|em|kbd|sub|sup|details|summary|p|a|img|div|span|table|tr|td|th)([[:space:]][^>]*)?/?|https?://[^>]*|!--.*)>$'
  ```

- **README-side slash parity** (slash-commands-§4): every slash verb the README names is a row of
  `NS.COMMANDS` (or the addon's dispatcher table) or a word its handler takes, with the addon's real slash;
  every player-facing `NS.COMMANDS` row is named somewhere in the README. Flag both directions, each with
  the code's `file:line`. `/<slash> diagnostics` in Reporting a bug is the real slash. **Not parity
  findings** (owner rulings of 2026-12-26): the settings CLI (`list`, `get`, `set`, `reset`, `resetall`),
  `perf`, `version` and a support verb that reports the client's API for the author (`probe`), all left
  to `/<slash> help`. `config` is named, in the configuration line beside the bare slash
  (`` `/<slash>` (or `/<slash> config`) ``); `profile`, `preset` and the window and addon on/off verbs
  are player-facing and named in their feature's sub-section.
- **Links resolve**: every relative link and image path names a file git tracks
  (`git ls-files --error-unmatch <path>`), and every `#anchor` matches a heading of this README by GitHub's
  slug rule. Absolute URLs are not fetched; a `github.com/<owner>/<repo>` link to a repo other than the
  roster's is a finding. One exception: in a new addon with no `docs/automated-tests/<run>/` bundle yet,
  the Tests badge's `docs/automated-tests/RESULTS.md` is not a finding; the first bundle creates it.
- **The de-AI pass** (anti-pattern #77) runs in `apply` over what this command changed (Step 3). In
  `check`, it is not re-run over the whole file; a passage that plainly reads as generated (the pass's
  list: uniform paragraph and sentence length, `**Bold lead.**` openers, rhetorical-question openers, see-saw pairs, the same move
  repeated across sections, rule-of-three padding, em-dash overuse, the AI vocabulary set) is listed as a
  finding with its lines.

## Step 3 — `apply`

Run only in `apply` mode (or from `sync-docs`). Edit `README.md` in place with `Edit`, writing the declared
line ending (the plugin's line-ending hook normalizes to it, but write it right the first time). Never touch
another file, apart from what *Commit* stages.

**What applies without confirmation**, because the standard fixes the result and no fact changes: the H1,
the badge row and the keep-in-sync badges, the clients sentence's wording and place, the License,
Standard and Tests badges linked (the image itself untouched), numbered lists turned into `- ` bullets (markers only: nothing reordered, merged, split or
reworded, unless an item cites another by number, which then names it in words), Reporting a bug brought
back to the fixed text with the real slash (or added when missing), the Issues section added when missing
(from the roster's Repository column), the `- ` prefixes in Version History (punctuation only), the Credits
moved last and brought into step with the shipped icon sets, the bundled-library inventory removed (keeping
only genuine external credit as `## Credits`, and removing any link or cross-reference to a deleted heading),
a section the list does not have removed (a `## What's new`, a `## Testing`, a logo), angle-bracket
placeholders written bare (keeping `[…]` for an optional argument), a broken link whose target is certain
(a renamed file, a moved heading), and the Usage restructure below.

**What needs the owner's confirmation**, one question per item, because a fact changes or the text has to
be written: a README claim the code does not back (ask before deleting; it may be intended), a slash verb
the README documents that does not exist, a player-facing verb the README never names (added as one sentence
in its feature's sub-section, within budget), a broken link with no certain target, a missing How it works
or description (drafted from the code and shown first), and a de-AI finding in text this run did not
otherwise touch. Run from `sync-docs`, these go through the sync's own confirmation step instead.

### Restructuring a Usage into feature sub-sections

When a Usage check fails, restructure the section. Choose the sub-sections for this addon from what it
does, not from a fixed list (the standard's outline for Search Master is an illustration, not a template),
then move the existing content under them:

- **Choose and order.** The first sub-section is the first-run path; the rest follow in the order a new
  player meets the features. Each heading is a feature name in the addon's own terms.
- **Keep every player-facing fact.** A slash verb, a setting, a default, a client difference or a caveat
  that was in Usage before is in Usage after. Add nothing the code does not back. The one addition the
  restructure makes is the closing configuration line, when it was missing.
- **No lead.** Text that sat between `## Usage` and the first heading moves into the first sub-section (or
  the sub-section of the feature it describes); nothing stays above the first `###`.
- **Move rather than reword.** Most sentences already belong to one feature; carry them across as they are.
  Rewrite only where a paragraph mixed two features and has to be split, or where a sentence leaned on the
  paragraph before it.
- **Then trim to the budgets** item 5 sets, per sub-section and for the whole section, cutting repetition
  first (a feature described twice, a sentence restating its heading). A sub-section still over its cap
  with nothing left to cut is split into two features, never padded out with a catch-all.
- **Keep the fixed pieces where item 5 puts them.** The `/<slash> skin` sentence in the sub-section about
  the addon's look. The configuration line as the section's last line, after the last sub-section's body,
  with no heading of its own; it counts toward the whole section only. A table becomes prose or, where its
  rows are genuinely parallel, a short bullet list.
- **Touch no other section.** The restructure is confined to `## Usage`.

Re-run the counter after the restructure; every row within its cap is the exit condition. The restructure
is one finding, not one per paragraph, wherever findings are counted against a confirmation threshold.

### The de-AI pass, the gate and the re-check

- **The de-AI pass** (documentation-§1, anti-pattern #77): run the `/humanize` skill over the text this run
  changed, or audit it against a published AI-writing pattern catalog, and fix what it finds. Apply it to
  what changed, not the whole file. It never rewords Reporting a bug's fixed text. Removal is half of it;
  prose stripped of every tell with no voice put back reads as a press release.
- **The gate.** Run the addon's commit gate as its `CLAUDE.md` names it, through the bounded runner
  (`~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua` and
  `~/.claude/dev-copilot/bin/ka0s-bounded luacheck .`, under each client profile a `retail+forever` addon
  gates on), since an addon's suite may read its README (the `[tests]` badge, the eol test). A red gate
  stops the run with nothing committed; say what failed.
- **The re-check.** Run Step 2 again on the rewritten file. Report what is left: each finding still open
  with why (waiting for a ruling, handed to another command, declined).

### Commit

Only with `commit`, and only when the gate is green: stage `README.md` by name (`git add README.md`,
never `-A` or `.`) and commit on the **current branch** with a subject naming the change (`README: Usage in
feature sub-sections (documentation-§1 item 5)`, say) and the session's attribution trailers. Never create
or switch a branch, and never stash, push, merge or tag. Run from `sync-docs`, never commit: the sync's own
flow owns that.

## The report

Print one report per addon, in this shape (and, from `sync-docs`, inside its Step 6 report):

```
## <Addon> — README <check|apply> (<YYYY-MM-DD>, standard vX.Y.Z)

| Rule | Result | Findings |
|---|---|---|
| H1 (documentation-§1 item 1) | pass | |
| Badge row and keep-in-sync (item 2) | 1 finding | README.md:5 Tests badge 812/812, test-cases.md has 830/830 |
| Usage (item 5, #148) | 3 findings | one 1250-word block; no configuration line; a settings table at :88 |
| ... one row per check in Step 2, including each not applicable with its reason ... |

### Usage outline
| # | Sub-section | Words |
|---|---|---|
| — | (lead) | 0 |
| 1 | Getting started | 214 |
| ... |
| — | (configuration line, README.md:141) | 19 |
|   | **Total** (target about N, cap N) | 1187 |
```

The outline is the counter's rows: the sub-section names in order with their word counts, the
configuration line on its own row with the line it starts on, the total with the fetched target and cap beside it. For `apply`, print
the outline before and after, name any fact that moved to a sub-section other than the one a reader would
guess, and add: what changed (per rule), a removed library inventory (what came out and what was kept as
Credits), the de-AI pass (that it ran and what it changed, or that the
README was not touched), the gate result, what is left from the re-check, and the commit (sha and branch)
or "not committed".

## Rules

- **Cite, never copy.** The standard's text, templates, fixed sections and numbers are read from the fetch;
  this command and its report name each check in a few words.
- **README only.** This command edits `README.md` and nothing else: never the TOC, code, `CLAUDE.md`,
  `docs/`, `libs/`, `Libs/` or `tests/_kit/`.
- **Never move a part another command owns**: the Version History rows (`bump-version`), the TOC Interface
  numbers (`wow-bump-interface`), the hero image line and the Screenshots images (`wow-screenshot-showcase`),
  the `LibKa0s icons:` declaration (`wow-revendor-libka0s`).
- **No version bump**: the TOC `## Version:`, the code's version constant and any version badge stay as
  they are.
- **No commit without `commit`, and never a push, merge, tag or stash.**

## Orchestrated mode

`orchestrated` in the arguments means an orchestrator's chain runs this command in a subagent, for the
addon at the cwd. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` (`<root>` is the
detector's `root=`) and follow it; this section says what it means here. Running the orchestrator is the
owner's ask for local commits on the work branch, never for a push. Without the word, nothing in this
section applies.

The arguments are `apply commit orchestrated`, with `rulings=<file>` or `clients=<value>` when the chain has
them.

- **This step is never skipped** as already done. When nothing changed, return `unchanged` and make no
  commit.
- **The README's facts are checked here too.** By hand, `sync-docs` checks them in its own run. In a chain
  its `docs` step runs with `no-readme` and leaves the whole README to this step. So also compare with the
  code: counts, file paths, commands, setting names, defaults, Interface numbers, and links to deleted files
  (`<root>/commands/sync-docs.md`, *Stale facts* and *Orphaned references*).
  - A wrong fact with one right answer is corrected, inside the de-AI pass.
  - A player-facing feature the README never mentions is a question.
- **Everything Step 3 lists under *What needs the owner's confirmation* is a question**, one per item, and
  the text stays as it was until the answer comes. `kind: readme`; `id: README:<the claim, verb or section in
  a few words>`, with no line number in it. Give the README line as evidence, the code's `file:line` where
  there is one, and the drafted text as `after`. `changes_files` is true, `blocks_release` is false.
- **Answers** filed under this step are applied first, then the checks run on the result.
- **A question left open** does not make the step fail. List the finding as still open in `summary`; the
  checklist judges it (releasing-§2.B16): one the owner answered `no` or `leave` is ruled, any other blocks.
- **An addon with no roster row** that was given `clients=` is not refused, and the missing row is not a
  finding: the chain writes it later.
- **What another command owns** (a missing Screenshots section, a Version History row, a stale case
  inventory) goes in `summary` with that command's name.
- **A standard that cannot be fetched, or a red gate,** returns `failed`.
