---
description: Re-vendor LibKa0s into an addon from the library's newest tag, then decide what to do with what arrived. Copies both payloads whole (libs/LibKa0s/ and tests/_kit/), rolls the CLAUDE.md provenance line in the same commit, writes or keeps the `LibKa0s icons:` declaration directly under it, prunes `media/icons/` to it with the tag's own `tools/prune-icons.lua`, honours the `LibKa0s forever:` line (no line means no) by pruning the files the tag's LibKa0sForever.xml lists and keeping the TOCs' LibKa0sForever.xml line only for yes, and keeps the README's icon-set credits in step, and reports the delta — per-file LibStub minors, both diffs, the kit-revision pairing rule, which majors this addon actually consumes, and contract changes under surfaces whose signature did not move, which are adoption blockers rather than candidates. Then works out which new surfaces are candidates for adoption, recommends per candidate with file:line evidence out of the library's own docs/api/, interviews you one at a time most-valuable-first, and implements what you accept — characterization test first, luacheck and the headless harness green, one commit per candidate. Declines are filed as GitHub issues. Takes the delta base from the addon's own CLAUDE.md provenance line, never the library's previous tag. Writes a frozen bundle to docs/revendor/<date>-v<tag>/, plus one consolidated span bundle (docs/revendor/<date>-v<first>-v<last>/) when tags the addon vendored went unrecorded. Read-only on libs/ and tests/_kit/ apart from the copy itself and the declaration-driven icon and Forever prunes; never pushes.
argument-hint: [path | repo names | all] [--tag vX.Y.Z]
allowed-tools: [Read, Glob, Grep, Bash, Edit, Write, AskUserQuestion]
---

Carry the current **LibKa0s** into the addon(s) in scope, and then decide what to do with what arrived. Scope comes from `$ARGUMENTS` (Step 1); with no arguments this is the repo at cwd.

## Before anything — confirm this is a WoW repo

Run `dev-copilot-profile` (Bash; if not found, `"${CLAUDE_PLUGIN_ROOT}/bin/dev-copilot-profile"`). It prints `profile=`, `kind=`, `repo=`, `name=`, `root=`, `reason=`.

- **`profile=generic`, and `$ARGUMENTS` names no target** (no path, repo name or `all`) — print exactly this and stop: "`/dev-copilot:wow-revendor-libka0s` is for WoW addon repos; this repo is detected as generic (<reason>). Add a `.dev-copilot` file with `profile=wow` to override." Do nothing else.
- **`profile=generic`, but `$ARGUMENTS` names targets** — the cwd is not what is being re-vendored, so it does not decide. Resolve the scope (Step 1) first, then apply the per-target rule below; refuse with the line above only if every resolved target comes back `generic`.
- **`profile=wow`** — Continue. When the scope (Step 1) names other repos, run the detector **per target repo** (`dev-copilot-profile <path>`) and skip — with a one-line note in the report — any target that comes back `generic`, or `kind=library` (LibKa0s does not vendor itself).

## What this is, and what it is not

`LibKa0s` releases; its consumers do not follow. Nothing announces the gap: the vendored copy still loads, every suite in the consumer stays green, and the only witness is somebody reading two changelogs side by side. The library's own `docs/releasing.md` documents the catch-up under *Re-vendoring consumers*, but as a release-side checklist a human runs once per consumer — and the harder half is written down nowhere executable: once the bytes are current, **which of the new surfaces should this addon adopt?**

This command is both halves, consumer-side, one repo at a time. It re-vendors, diffs, recommends, interviews, plans, and implements.

**Keep it apart from its neighbors.** These lines are all places a run will otherwise blur:

| Against | The line |
|---|---|
| `/dev-copilot:wow-revendor-standards` | Same verb, different object. That one carries the standard's **reference** down and must never copy its text into a repo (anti-pattern #49). This one carries the library's **bytes** down, and writes code. |
| `/dev-copilot:wow-scaffold` (run by `/dev-copilot:wow-new-addon`) | First adoption at scaffold time. This is re-vendor and incremental adoption forever after. |
| `/dev-copilot:run-tests` | That command owns running suites as a gate and offers to fix what is red. This runs them as its own stage gates and **stops** on unrelated red rather than fixing it mid-run. |
| `/dev-copilot:bump-version` | It must **never** roll the provenance `vX.Y.Z` — that is the library's tag, not the addon's. **This command is the only one that moves it.** |
| `/dev-copilot:sync-docs` | It owns migrating a provenance line out of a README as part of a doc sweep. This command removes only a README line it has **just superseded**, in the same commit as the bytes. |
| `LibKa0s/docs/adoption-report.md` | Read-only, library-side, every consumer at once. This is write-side, consumer-side, one repo at a time. |
| `/dev-copilot:wow-harvest-standards` | It reads `docs/revendor/` bundles as evidence. They are **frozen** — never edit a past bundle. |

This is one of the few specs in this plugin that write an addon's own Lua. Step 7's fences are what make that safe; do not relax them.

## Step 0 — Pre-flight: does each addon's newest bundle state the right base?

Report only; it writes nothing and fixes nothing. For every addon in the standards roster (`../WowAddonStandards/standards/ADDONS.md`, *In-scope addons*), compare the base on line 1 of its newest `docs/revendor/` bundle with the provenance tag the addon carried just before the commit that vendored that bundle's tag. Run it from the target addon's root:

```sh
# Named variables only: Claude Code substitutes a dollar-digit positional anywhere in a command spec
# with the user's argument words, so neither this block nor its function may take one.
tag_at() {  # the provenance tag in "$repo"'s CLAUDE.md at revision "$rev"
  git -C "$repo" show "$rev:CLAUDE.md" 2>/dev/null |
    grep -oE 'Bundles \[LibKa0s\]\([^)]*\) v[0-9]+\.[0-9]+\.[0-9]+' |
    grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1
}
roster=../WowAddonStandards/standards/ADDONS.md
sed -n '/^## In-scope addons/,/^## Ka0s-owned/p' "$roster" |
  sed -nE 's/^\| [^|]+ \| `\.\.\/\.\.\/([A-Za-z0-9]+)\/` \|.*/\1/p' | while read -r a; do
  repo=../$a
  b=$(find "$repo/docs/revendor" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | while read -r d; do
        [ "$(basename "$d" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | wc -l)" -lt 2 ] && echo "$d"
      done | sort -V | tail -1)                                       # single-tag bundles only
  [ -n "$b" ] || { echo "$a: no store"; continue; }
  tags=$(head -1 "$b/01_DELTA.md" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+')
  said=$(echo "$tags" | head -1); new=$(echo "$tags" | tail -1)
  c=$(git -C "$repo" log --format=%H -- libs/LibKa0s tests/_kit CLAUDE.md | while read -r h; do
        [ "$(rev=$h; tag_at)" = "$new" ] && [ "$(rev="$h^"; tag_at)" != "$new" ] && { echo "$h"; break; }
      done)
  was=$(rev="$c^"; tag_at); s=$(git -C "$repo" rev-parse --short "$c")
  if [ "$said" = "$was" ]; then v=ok; else v="MISMATCH: bundle base $said, provenance before $s was $was"; fi
  echo "$a  $(basename "$b")  base $said  vendored-before $was@$s  $v"
done
```

"Newest bundle" means the newest **single-tag** bundle. A span bundle (Step 3h: a folder named for two tags) records tags carried by sweeps, and its line 1 is not a base and a new tag. A back-fill span is dated the day it is written, so it often sorts after the addon's newest ordinary bundle, and reading its first and last span tags as base and new reports a false `MISMATCH`. The sort is `sort -V`, not `sort`, so two bundles on one day order by version across a digit-width change (`v1.99.0` before `v1.100.0`).

The re-vendor commit is the newest one touching either payload or `CLAUDE.md` whose provenance line names the bundle's new tag while its parent's does not; the base is the tag at that parent. Both payload paths again, because a kit-only re-vendor rolls the line from `tests/_kit/` alone, and `CLAUDE.md` because a provenance-only roll touches neither. Print the table before Step 1 and carry any `MISMATCH` row into that addon's 3a correction paragraph when it is re-vendored. A missing `../WowAddonStandards` checkout is a **stated skip** of this step, never a pass.

## Step 1 — Resolve the scope

The `$ARGUMENTS` tokens, in any order:

- **`--tag vX.Y.Z`** → re-vendor that tag instead of the newest. Everything else is unchanged.
- **`orchestrated`**, **`rulings=<file>`** → an orchestrator's chain is running this command; see *Orchestrated mode* at the end. They name no target.
- **absent, or a path** → the repo at that path, defaulting to cwd. **This is the default.**
- **repo names** → those siblings, matched case-insensitively. No match → say so, list the candidates, stop.
- **`all`** → every sibling directory holding a `libs/LibKa0s/`:

  ```sh
  ls -d ../*/libs/LibKa0s 2>/dev/null
  ```

  The filesystem is authoritative here, not the library's Consumers table — that table is maintained by hand and the wiring is not. A repo with `libs/LibKa0s/` that the table does not name is worth reporting, but it is still in scope.

Targets are processed **sequentially, never fanned out.** Each one costs the user a decision per candidate, and concurrent interviews are not interviews. Announce the roster before starting and say which repo you are on at each transition.

A target that is not an addon repo — no `.toc`, or no `libs/LibKa0s/` — is **skipped with a reason**, not scaffolded. This command re-vendors an existing adoption; a first adoption is `wow-scaffold`'s.

## Step 2 — Resolve the library, and take the payload from the tag

The library is the sibling checkout `../LibKa0s`, relative to the target's parent.

**Absent → hard stop.** There is nothing to copy, and there is no raw-GitHub fallback: the payload now includes `media/` (icon TGAs, statusbar textures, a font), and pulling binaries over `curl` to reconstruct a tree is a worse copy of a copy that is sitting on disk.

Resolve the version:

```sh
git -C ../LibKa0s tag --sort=-v:refname | head -1
```

Then extract **from that tag**, not from the working tree:

```sh
git -C ../LibKa0s archive <tag> LibKa0s testkit tools | tar -x -C <scratch>/
```

`tools/` is extracted only for `prune-icons.lua`, which `dofile`s `../testkit/vendor_sync.lua` beside it (LibKa0s `tools/prune-icons.lua`, its `VendorSync` load), so the prune and the consumer's gate share one declaration parser at one tag. It is never copied into the addon. The pathspec is the folder, not the file: `tools/` exists at every tag back to at least v1.71.0, while naming `tools/prune-icons.lua` makes `git archive` exit 128 at any tag before v1.75.0. If `<scratch>/tools/prune-icons.lua` is absent, the tag predates v1.75.0: it has no prune and no declaration-aware kit (kit revision below 40), so skip 3i, 3j, the prune and the credits, and say so in the report.

**This distinction is load-bearing and is not a stylistic preference.** The consumer's own `tests/test_vendor_sync.lua` reads the provenance line, resolves the tag it names, and asserts both vendored payloads match the library **at that tag**, file by file. A copy taken from a dirty checkout passes `diff -r` against the sibling and then fails the consumer's gate — which is exactly how the untagged kit revision was caught upstream. Re-vendor from a tag, and move the line in the same commit.

If `git archive` fails, or the working tree is dirty in a way that suggests the user meant the tree rather than the tag, **say so and ask**. Never silently take `master`.

## Step 3 — Establish the delta → `01_DELTA.md`

Seven reads, one record (3h) and two pre-copy checks (3i, 3j). **Each one is recorded with the command that produced it — a claim without its command is not a finding.**

### 3a. Claimed version

```sh
grep -n '[Bb]undles' <Addon>/CLAUDE.md
```

Grep case-insensitively and tolerate mid-sentence phrasing. What the template fixes is the **shape, not the wording**: a line that names the library and names the version satisfies it wherever it sits in a sentence. A capital-anchored sweep once reported a repo as carrying no provenance line at all when it had always had one. Do not rewrite two true lines to look alike.

**The delta base is the tag this provenance line names.** It is the tag the addon actually vendored last, and it is **never "the library's previous tag"**: an addon can sit several releases behind, and it can have taken a kit-only re-vendor that rolled the line while the library bytes stayed put. Cross-check it against the last commit that touched either payload, and the provenance line as that commit left it:

```sh
c=$(git -C <Addon> log -1 --format=%H -- libs/LibKa0s tests/_kit)
git -C <Addon> show "$c:CLAUDE.md" | grep -oE 'Bundles \[LibKa0s\]\([^)]*\) v[0-9]+\.[0-9]+\.[0-9]+'
```

Walk **both** paths. A kit-only re-vendor touches `tests/_kit/` alone and still rolls the line, and a walk over `libs/LibKa0s` by itself never sees it. The two answers agree, or the disagreement is a finding reported before anything is copied, the same as 3b's.

**One disagreement is not a finding: a provenance-only roll.** The line can roll in a commit that touches neither payload folder. The usual cause is a re-vendor split across two commits: the payload lands in one and the line moves in a later one (AuraMaster's v1.45.0, whose `OptionsWidgets.lua` landed in `4ebdb4a` and whose line rolled in `8923a1a`). The walk above then returns the payload commit, and its line names the older tag. Before reporting, check that the addon's payload today is the library's payload at the tag the line claims, which is what the addon's own `tests/test_vendor_sync.lua` asserts:

```sh
git -C <Addon> log --format='%h %s' "$c..HEAD" -- CLAUDE.md                          # the rolls since
t=<scratch>/claimed; mkdir -p "$t"
git -C ../LibKa0s archive <claimed> LibKa0s testkit | tar -x -C "$t"
diff -rq "$t/LibKa0s" <Addon>/libs/LibKa0s && diff -rq "$t/testkit" <Addon>/tests/_kit && echo payload-matches
```

`payload-matches` printed → a provenance-only roll; the line is right and the base is the tag it names. Not printed → the disagreement stands and is reported. With the base settled, every range in this run is `<base>..<new>`:

```sh
git -C ../LibKa0s log --oneline <base>..<new>
git -C ../LibKa0s diff --stat <base> <new>
```

Record the base in `01_DELTA.md` with the commands that produced it. Line 1 of that file is exactly `Delta: LibKa0s <base> -> <new>`, for example `Delta: LibKa0s v1.55.0 -> v1.56.0`. The standards audit's re-vendor check reads the tags off that line, so it carries both tags and nothing else that looks like one. Library tags inside `<base>..<new>` that this addon never vendored need no record of their own: the range above already covers them.

**A misstated base in a frozen bundle is corrected here, once, and never there.** Run Step 0's pre-flight for this addon. If the newest existing bundle's line 1 names a base that disagrees with the provenance line at the re-vendor before it, add one paragraph to the **new** bundle's `01_DELTA.md` naming the old folder, the base it stated, the base the history shows, and the command that shows it. Never edit the old bundle (`audit-review-history`: a frozen bundle is corrected by the next bundle, never rewritten).

### 3b. Actual version

```sh
grep -hoE 'local (MAJOR, )?[A-Z_]*MINOR *= *("[^"]+", *)?[0-9]+' \
  <Addon>/libs/LibKa0s/*.lua
```

The line is a **claim**; the minors are the **fact**. Disagreement between them is itself a finding, reported before anything is copied — a line ahead of the bytes means somebody rolled the version without the payload, and a line behind means the reverse.

### 3c. Per-file minor delta

Old versus tag, every shipped file by its **exact constant name**. A major's own file declares `local MAJOR, MINOR`. A secondary file attaches to a shell that already owns that local, so it carries its own `<NAME>_MINOR` instead: `WIDGETS_MINOR`, `TABS_MINOR`, `COMPOSE_MINOR`, `SCROLL_MINOR`, `DRAG_MINOR` and `PANEL_MINOR` as of v1.55.0. Keep no table of those names here; derive it. The file list comes from the tag's `LibKa0s/LibKa0s.xml`, and each file's constant from the one grep whose `[A-Z_]*MINOR` matches every one of them:

```sh
for f in $(git -C ../LibKa0s show <new>:LibKa0s/LibKa0s.xml | grep -oE 'file="[^"]+\.lua"' | cut -d'"' -f2); do
  printf '%s  old: %s  new: %s\n' "$f" \
    "$(grep -hoE 'local (MAJOR, )?[A-Z_]*MINOR *= *("[^"]+", *)?[0-9]+' <Addon>/libs/LibKa0s/"$f" 2>/dev/null)" \
    "$(git -C ../LibKa0s show <new>:LibKa0s/"$f" | grep -hoE 'local (MAJOR, )?[A-Z_]*MINOR *= *("[^"]+", *)?[0-9]+')"
done
```

**The XML is what shipped; a list of names in this spec is only what the names looked like the day it was written.** A module added upstream must appear in this delta without anyone editing this spec. A file whose `old:` column is empty is new in this range.

A consumer behind on any file is **cross-major skew**, and it is the most serious thing this step can find: it is the failure mode whole-folder vendoring exists to prevent, and it does not announce itself at runtime. Report the file, both minors, and what the consumer therefore does not have.

### 3d. Both diffs — and read the difference between them

For each payload, both directions:

```sh
diff -r --strip-trailing-cr <scratch>/LibKa0s <Addon>/libs/LibKa0s   # content — MUST be empty
diff -r                     <scratch>/LibKa0s <Addon>/libs/LibKa0s   # bytes  — SHOULD be empty
diff -r --strip-trailing-cr <scratch>/testkit <Addon>/tests/_kit
diff -r                     <scratch>/testkit <Addon>/tests/_kit
```

Four readings, and only one of them is a fork:

- **Content dirty** → a copy has genuinely forked. Re-vendoring is the fix.
- **Content clean, bytes dirty** → **nothing has forked.** The two checkouts merely disagree about line endings, which `git status` will never show you because the blobs are LF on both sides either way. The fix is to renormalize whichever side drifted (`git add --renormalize .`; if the working tree does not flip, delete the affected paths and `git checkout -- .` to pull them back through the filter). It is **never** an edit to `libs/` — editing the vendored copy to settle a line-ending disagreement creates a fork to fix a fork that was not there.
- **`Only in <Addon>/libs/LibKa0s`** → a file removed upstream that survives here. See Step 4.
- **`Only in <scratch>/LibKa0s/media/icons…`** → in a consumer whose `CLAUDE.md` carries a `LibKa0s icons:` line, these are the icons it did not declare. That is the declaration working: not a fork, and not anti-pattern #45/#48. A declared icon that is missing, a `differ` line under `media/icons`, or an `Only in <Addon>/…/media/icons` line is drift.
- **`Only in <scratch>/LibKa0s: <file>`** for a file the tag's `LibKa0sForever.xml` lists → in a consumer whose `LibKa0s forever:` line says `no` (or that has no line), the Forever prune working (3k). Any other `Only in <scratch>` line outside the declared-prune folders (`media/icons/`, `media/sounds/`) is a payload that did not land.

### 3e. Consumption map

```sh
grep -rnoE 'LibStub\("LibKa0s-[A-Za-z]+-1\.0", true\)' <Addon> --include='*.lua' \
  | grep -v '/libs/' | grep -v '/tests/'
```

Every lookup site, with its file. A major present in the payload with **no lookup anywhere** is an unadopted module, and feeds Step 5. A second lookup site nobody recorded is worth naming on its own — that is how a consumer's schema file went unnamed in the library's Consumers table for a whole adoption cycle.

### 3f. Kit revision, and the pairing rule

```sh
grep -n 'Kit.VERSION' <scratch>/testkit/framework.lua <Addon>/tests/_kit/framework.lua
```

**A consumer taking LibKa0s v1.9.0 or newer MUST take kit revision 11 in the same commit.** Before revision 11, `vendor_sync.lua` listed one directory level and normalized line endings on everything — it reads `media` as a file, and would mangle the comparison of any binary containing the byte pair `0D 0A`. Since both payloads are copied whole in Step 4 this is satisfied by construction, but state it in the bundle: it is the reason the two payloads move together rather than independently.

### 3g. Contract delta — what moved without changing shape

Every read above compares a **number** or a **byte**, and there is one class of change neither can see: a surface that keeps its name, keeps its arguments, and changes what it does with them — *when* it is called, or what it now requires back from something the host supplied. That change arrives on the copy in Step 4, and then passes `luacheck`, passes the headless harness, and passes `tests/test_vendor_sync.lua`, which compares bytes and finds the bytes perfectly correct. It is wrong only on screen.

The worked example is the one this read was written for. `OptionsCompose.lua` minor 2 wrapped each of its three media rows as `values = function() return O.LSMValues(t) end`, so the host's member was reached at **dropdown-render** time and a member returning a *table* worked. Minor 3 drops that wrapper — `values = O.LSMValues(t)` — so the member is read **once, at row-declaration time**, and whatever it hands back is assigned straight into `values`. No signature moved on either side, and neither shape errors. MultiMeters, as of `MultiMeters@ee0d1fe:settings/Schema.lua:670`, supplied its composer member as a caller of its `lsmValues` factory (`function(mediaType) return lsmValues(mediaType)() end`), which returns a table: correct against minor 2, and under minor 3 it freezes that addon's font and texture dropdowns at whatever media happened to be registered when the schema file loaded. (Its adoption commit `ae2502a` passes the factory itself; the member now lives in MultiMeters `settings/Schema_Compose.lua`, assigned from `lsmValues`.) The library states the tightened half in the seam itself, in the `CONTRACT, for a host that supplies its own O.LSMValues` paragraph of LibKa0s `LibKa0s/OptionsCompose.lua`'s doc comment on `lib.__AttachCompose`, and in its API document `docs/api/Options/version-14.13.3.3-docs.md` under `### The one contract that tightened, for a host that supplies its own LSMValues` and `## Compatibility` — including the one-line host fix, which is to pass the deferred reader rather than a caller of it.

**Which majors to read.** The ones 3c says moved a minor, intersected with the ones 3e says this addon actually looks up. A contract that changed under a module nobody consumes is not this addon's problem, and reading it anyway is how a delta report becomes long enough that nobody finishes it.

**Read both documents, not the new one.** `docs/api/<Major>/version-<minors>-docs.md` is written once per shipped version and never edited afterwards, so the old contract is still on disk exactly as the addon was built against it. Walk forward from the version the addon is on by each header's `Superseded by` row, which names the next document *and* glosses what moved in it, rather than guessing filenames. For `Options` and `Perf` the version key is a composite of every file's minor in load order — `14.13.2.3` is Options 14, Widgets 13, Compose 2, Scroll 3 — so the filename tells you that *something* moved and never which member:

```sh
git -C ../LibKa0s show <tag>:docs/api/<Major>/version-<new>-docs.md | head -20   # the header table
diff <(git -C ../LibKa0s show <base>:docs/api/<Major>/version-<old>-docs.md) \
     <(git -C ../LibKa0s show <new>:docs/api/<Major>/version-<new>-docs.md)
```

**Then read that diff for what is *not* new.** A `Since` marker is an addition; it belongs to Step 5, where the user decides. A changed sentence under a surface that already existed, or a MUST that appeared in this range, is a contract change and belongs here — the library documents its half of a seam by stating what the host owes it, and a new MUST is a MUST somebody's existing code was written before. In the worked example the document says so outright, in a section that did not exist a version earlier — "The one contract that tightened, for a host that supplies its own `LSMValues`" — and the `LSMValues` row itself gains a sentence while its surface, its `Since` marker and its arguments all stay put. That is the signature of this class: the tables look unchanged and the prose around them does not.

**Then bind it to what this addon actually hands over.** The `__Attach*` entry points are where a host passes members the library calls back, so they are where a moved call site can reach it:

```sh
grep -rn '__Attach[A-Za-z]*' <Addon> --include='*.lua' \
  --exclude-dir=libs --exclude-dir=Libs --exclude-dir=_kit
```

For each site, list the members the addon supplies and check every one against the new document's stated contract — the return shape, and when the library calls it. **A host-supplied member whose call site moved is the shape to look for**, and it is the whole class in a sentence.

**A contract change is an adoption blocker, not a candidate.** The distinction decides who is asked. A candidate is something this addon may decline and remain correct; a blocker is something it is *already* wrong about the moment the bytes land, so Step 6 never offers it and Step 5 never lists it. Record it in `01_DELTA.md` under its own **Blockers** heading with both documents' `file:line`, name it in `05_SUMMARY.md`, and fix the host in **Step 4's commit**, beside the payload and the provenance line — for the same reason those two already travel together, which is that there is no green-and-broken state worth leaving in the repo overnight.

If the fix needs a decision rather than an edit — the host's shape is deliberate, or the right replacement is not obvious from the document — **stop before the copy** and report the blocker with both versions quoted. Staying one release behind is recoverable and visible. Landing a payload that silently breaks a page, under a commit message saying every suite was green, is the outcome this read was written to prevent.

### 3h. Tags this addon vendored and never recorded → a consolidated span bundle

3a's base answers "what did the addon carry last?" This read answers a different question: did every tag the addon **vendored** get a bundle? The listing is the standards audit's re-vendor check (`AUDIT.md`, *Check every re-vendor commit has its bundle*), run before this run's copy:

```sh
cd <Addon>
horizon=$(ls -1 docs/revendor | sort | head -1 | cut -c1-10)   # the store's first bundle

tag_at() {  # the provenance tag in CLAUDE.md at revision "$rev" (named: no positionals in a spec)
  git show "$rev:CLAUDE.md" 2>/dev/null |
    grep -oE 'Bundles \[LibKa0s\]\([^)]*\) v[0-9]+\.[0-9]+\.[0-9]+' |
    grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1
}
{ git log --since="$horizon 00:00" --format=%H -- libs/LibKa0s tests/_kit     # the audit's walk
  git log --since="$horizon 00:00" --format=%H -- CLAUDE.md | while read -r c; do
    [ "$(rev=$c; tag_at)" != "$(rev="$c^"; tag_at)" ] && echo "$c"          # rolled here
  done
} | while read -r rev; do tag_at; done | sed '/^$/d' | sort -uV > <scratch>/vendored.txt

for b in docs/revendor/*/; do
  n=$(basename "$b" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | wc -l)
  if [ "$n" -ge 2 ]; then
    head -1 "$b/01_DELTA.md" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+'
  else
    t=$(basename "$b" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1)
    [ -n "$t" ] || t=$(head -1 "$b/01_DELTA.md" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | tail -1)
    [ -n "$t" ] && echo "$t"
  fi
done | sort -uV > <scratch>/recorded.txt

grep -vxF -f <scratch>/recorded.txt <scratch>/vendored.txt       # vendored, in scope, unrecorded
```

This walk adds to the audit's two paths the `CLAUDE.md` commits that **roll** the provenance line, Step 0's "rolled here" test. A tag can arrive as a provenance roll alone, touching neither payload folder, when its re-vendor was split and the payload landed in an earlier commit still carrying the old line (AuraMaster's v1.45.0: payload in `4ebdb4a`, line rolled in `8923a1a`). The addon still claims to carry that tag, so the span names it; a tag recorded twice costs nothing, and one left off is reported unrecorded. A `CLAUDE.md` commit that leaves the line alone, such as a standards-reference refresh, is not counted: it would bring in whatever tag the line already named, vendored before the horizon and outside the audit's scope. The `--since` bound carries `00:00` because git fills a bare date's time of day from the clock and would drop the horizon's own morning. A store with no bundle yet has no horizon and nothing to back-fill; it is measured from this run on.

**Empty output → nothing to write.** Otherwise write **one** consolidated span bundle beside this run's own, shaped exactly as `audit-review-history` fixes it, because the audit's check reads it:

- folder `docs/revendor/<YYYY-MM-DD>-v<first>-v<last>/`, named for the first and last unrecorded tags;
- `01_DELTA.md` and `05_SUMMARY.md` **only**. The middle three record deliberation, and a span carried by sweeps had none;
- line 1 of `01_DELTA.md` exactly `Delta: LibKa0s v<first> -> v<last> (span: v<first> v<...> v<last>)`, the `span:` list naming **every** unrecorded tag in version order, first and last included. A tag left off that line is a tag the audit reports as unrecorded. Below it, the two listing commands and their output;
- `05_SUMMARY.md` with one line per tag: `v<X.Y.Z>: carried by sweep, nothing adopted`, or the short sha of the commit that adopted something from it.

Library tags the addon never vendored do not belong on the span line; the addon did not carry them, so there is nothing to record. The span bundle is written in the same run as this re-vendor's bundle and is frozen from then on like every other.

### 3i. The icon declaration → `01_DELTA.md`

From v1.75.0 `media/icons/` is the one carve-out from whole-folder vendoring: the consumer ships exactly the icons its `LibKa0s icons:` line declares, and `tests/test_vendor_sync.lua` gates declared == shipped (`library-stack-§7`, *The icon subset*).

**(a) Read it.**

```sh
grep -n 'LibKa0s icons:' <Addon>/CLAUDE.md
```

It must be the **next non-blank line** after the provenance line. The kit's parser (`testkit/vendor_sync.lua`, `VendorSync.iconDeclaration`) refuses a line anywhere else, and refuses a second one.

**(b) A provenance line that runs on into prose is a blocker.** So is prose as the next non-blank line under it. Either way there is nowhere for the declaration to sit, so split the sentence in Step 4's commit: the provenance sentence ends its line, the declaration follows, and the prose resumes below. Measured examples on 2026-10-22: LootHistory `CLAUDE.md:56` (`… v1.71.0 (MIT) — the Ka0s-owned shared …`) and PanelMaster `CLAUDE.md:50` (`… v1.71.0 (MIT). That line is the …`). They are examples, not a list; read the target's own line.

**(c) No line yet → derive one.** Never from `Media.Icon(` greps alone, which find nothing in a roster addon, because every addon resolves art through its own seam. Read:

- every call of the addon's media seam (`NS.Icon(`, `KCM.Icon(`, `NS.IconMarkup(`, and the like);
- the data tables and constants that feed it (`icon =`, `art =`, `HANDLE_ICON`, …);
- the **library-drawn** names for the surfaces the addon wires, taken from the **tag's** `docs/releasing.md` table under *Library-drawn icons are the host's to declare* and the tag's `CHANGELOG.md` *What a consumer owes* list, never from this spec. At v1.75.0 that set is closed at `close` (`Core.MakeCloseButton` given an addon name: the debug console, `PerfPanel` without `decorate`, the Widgets copy window), `copy` and `clear` (the debug console's title-bar buttons), and `info` (an Options id list whose spec passes no `helpIcon`).

Art a widget takes from its host, such as `W.TestStrip`'s mark or the Sim step panel's done tick, is a host call, so the seam read above finds it. It is not library-drawn and does not join the closed set.

**(d) `all (<chooser>).`** is allowed only when the addon's UI lets the player choose among the catalog, and the kit requires the parenthesised reason. QuickComms is `all (icon browser).`, or whatever chooser wording its line already carries.

**(e) Show the proposed line with `file:line` evidence for every name, and confirm it with the user before the copy.** In a cross-repo run whose bundle pre-decides the line (its `items.tsv` or the item spec), record it in `01_DELTA.md` as decided and do not re-ask. Either way, say that hand lists have drifted before (KickCD `tests/test_mediasetup.lua:28`, WhatGroup `tests/test_mediasetup.lua:19`), and that the owner's in-client smoke is the backstop: a pruned icon still resolves to a path and draws blank, and the gate cannot see a name the host forgot to declare.

### 3j. Tests that assume the whole icon folder (a blocker class)

```sh
grep -rn "media/icons\|lib.ICONS\|\.ICONS)" <Addon>/tests --include='*.lua' | grep -v '/_kit/'
```

A suite that opens a file for every catalog name goes red after the prune (AbsorbTracker `tests/test_mediasetup.lua:111-121`). So does one that asserts a file the addon no longer declares (AbsorbTracker `tests/test_optionssetup.lua:538-546`). Both are blockers in 3g's sense, and both are fixed in Step 4's commit: delete the whole-catalog loop, because the kit gate already enforces declared == shipped, and narrow a file assertion to declared names. **Never write a second declaration parser in the addon**; the kit's is the one.

### 3k. The Forever declaration → `01_DELTA.md`

From the tag that ships `LibKa0s/LibKa0sForever.xml` (LibKa0s#153), the Forever-only files (ForeverDB, Recipes, GatherNodes and their kin) leave `LibKa0s.xml` and load only through that second XML, which an addon's TOC lists only when it uses them. The consumer says which it is in one line of its root `CLAUDE.md`:

> LibKa0s forever: yes.   (or `no.`)

**No line means `no`.** The line sits directly under the `LibKa0s icons:` line, or under the `LibKa0s sounds:` line when the addon has one, and there is only one. Spell it as the tag's `testkit/vendor_sync.lua` parses it; the consumer's `tests/test_vendor_sync.lua` enforces it. **A tag without `LibKa0sForever.xml` predates the split: skip 3k and the Forever half of Step 4 entirely**, and write no line.

**(a) Read the line and the tag's list.** Set `addon` and `scratch` first:

```sh
# named variables only: Claude Code substitutes a dollar-digit positional anywhere in a command spec
xml="$scratch/LibKa0s/LibKa0sForever.xml"
if [ ! -f "$xml" ]; then
  echo "forever: skip"
else
  n=$(grep -c '^[-* ]*LibKa0s forever:' "$addon/CLAUDE.md")
  decl=$(sed -n 's/^[-* ]*LibKa0s forever:[[:space:]]*\([A-Za-z]*\).*/\1/p' "$addon/CLAUDE.md" | tr 'A-Z' 'a-z')
  if [ "$n" -gt 1 ]; then decl=refused; elif [ "$n" -eq 0 ]; then decl=no; fi
  case "$decl" in yes|no|refused) ;; *) decl=refused ;; esac
  echo "forever: $decl"
  sed -nE 's/.*<(Script|Include) file="([^"]*)".*/\2/p' "$xml" | tr '\\' '/'
fi
```

It prints `forever: yes`, `no`, `skip` or `refused`, then every file the tag's `LibKa0sForever.xml` loads, relative to `libs/LibKa0s/`. `refused` (two lines, or a value that is neither yes nor no) stops the run until the line is fixed. A listed file that the tag's `LibKa0s.xml` **also** loads is a library defect: report it as `[upstream]` and stop, because pruning it would break every client.

**(b) Check the answer against the code.** An addon that reads a Forever-only member needs `yes`:

```sh
grep -rnE 'ForeverDB|Recipes|GatherNodes' <Addon> --include='*.lua' --exclude-dir=libs --exclude-dir=_kit
```

Hits under `no` (or under no line) are a **blocker** in 3g's sense: the prune would leave the addon calling a member that never loaded. No hits under `yes` is a finding: the addon pays the parse for nothing. In both cases propose the right value with `file:line` evidence and confirm it with the user before the copy. In a cross-repo run whose bundle pre-decides the value (its `items.tsv` or the item spec), record it here as decided and do not re-ask. With no line yet, the value written is `no` unless that evidence or the bundle says `yes`.

**(c) The TOCs.** List every TOC that loads the library:

```sh
grep -n 'LibKa0s' <Addon>/*.toc
```

Under `yes` each of them carries `libs\LibKa0s\LibKa0sForever.xml` on the line directly after `libs\LibKa0s\LibKa0s.xml`. Under `no` none of them names `LibKa0sForever.xml`. Record what Step 4 will add, move or remove.

Write all of this to `docs/revendor/<YYYY-MM-DD>-v<new>/01_DELTA.md` **before copying anything.** 3g is why that ordering is a rule rather than a habit: a blocker found after the copy is a blocker found in a repo that is already carrying it. If the delta is empty — same tag, both diffs clean, kit revision matching, nothing in 3g — say so, write the bundle, and stop. There is nothing to adopt from a release the addon already has.

## Step 4 — The copy

Both payloads, **whole folders, always. Never one module.**

```sh
cp -r <scratch>/LibKa0s/.  <Addon>/libs/LibKa0s/
cp -r <scratch>/testkit/.  <Addon>/tests/_kit/
# both diffs, both directions (3d): content MUST be empty against the WHOLE copy, before the prune
# roll the provenance line AND write or keep the `LibKa0s icons:` line under it (below),
# and the `LibKa0s forever:` line under the icons/sounds lines (3k; not for a tag that predates it)
lua <scratch>/tools/prune-icons.lua <Addon>
# 3k: under `no`, prune the Forever-only files; under either value, fix every TOC (below)
```

The order is the point. The diffs prove the whole tag landed; only then does the prune cut `media/icons/` down to the declaration. The tool reads the line from `<Addon>/CLAUDE.md`, prints every path it removes and ends with a `kept N, removed M` line. It refuses an unknown name and then removes nothing.

**A refusal from the prune stops the run.** Its causes are a typo, a name the tag does not carry, or an earlier prune that already removed the name. Re-copy `media/icons` from the extract (`cp -r <scratch>/LibKa0s/media/icons/. <Addon>/libs/LibKa0s/media/icons/`), correct the line, and run it again. **Never hand-delete icons.**

Per-module re-vendoring is exactly how cross-major skew gets manufactured: an addon ends up carrying a new `Perf.lua` over an old `Core.lua`, or a `Core.lua` that never arrived at all. The only negotiation between majors is a **floor** — a dependent file names the minimum `NEEDS_CORE` it needs and returns before `NewLibrary` if the dependency is missing or older, so the module is **absent** rather than half-wired. That is the honest failure. Nothing negotiates the other direction.

**The Forever prune (3k; skipped for a tag without `LibKa0sForever.xml`).** Under `yes` nothing is pruned. Under `no` (or no line), the files 3k (a) listed are deleted from `<Addon>/libs/LibKa0s/`, by exactly that list, after the diffs and never before:

- If the tag's `tools/prune-icons.lua` reads the line (`grep -q 'LibKa0s forever' <scratch>/tools/prune-icons.lua`), its run above already removed them: check its output names every listed file, and never delete them a second time by hand.
- Otherwise delete each listed path yourself (`rm -- <Addon>/libs/LibKa0s/<path>`, one per listed file), and report each by name.
- `LibKa0sForever.xml` itself stays as copied (an XML no TOC lists loads nothing) unless the tag's `testkit/vendor_sync.lua` expects it gone. The consumer's `tests/test_vendor_sync.lua` judges the result either way.
- **Never prune a file the list does not name**, and never edit `LibKa0s.xml` or `LibKa0sForever.xml`.

**The TOC line.** In every TOC 3k (c) found: under `yes`, `libs\LibKa0s\LibKa0sForever.xml` sits on the line directly after `libs\LibKa0s\LibKa0s.xml` (add it, or move it there); under `no`, remove any line naming `LibKa0sForever.xml`. Keep the TOC's own line endings (CRLF in an addon) and touch no other TOC line.

**`cp -r` adds and overwrites; it does not delete.** A file removed upstream survives in the consumer, and the copy alone will never say so — the diffs are what catch it, as an `Only in <Addon>/libs/LibKa0s` line. That is one of the **three** cases where deleting inside `libs/` is correct, and it is done only against that diff output, never on inference. The second is the icon prune above, which only the tag's `tools/prune-icons.lua` performs, driven by the `LibKa0s icons:` declaration and never by hand. The third is the Forever prune, driven by the `LibKa0s forever:` line and the tag's own `LibKa0sForever.xml` list. Report every such deletion by name.

`tests/_kit/` is a sibling of the library's ship folder and never goes under `libs/` — `libs/` is the ship payload and the kit must never be zipped. Under `tests/` it is already covered by the `- tests` entry every addon's `.pkgmeta` carries, so this needs no packaging change.

Then re-run both diffs in both directions. **Before the prune, content MUST be empty.** If it is not, stop and report — do not proceed to adoption on a payload that did not land. After the prune, the only allowed differences are the `Only in <scratch>/LibKa0s/media/icons…` lines for the icons the addon did not declare (3d), and under `forever: no` the `Only in <scratch>/LibKa0s` lines for the files 3k (a) listed, and `tests/test_vendor_sync.lua` is the check that the rest still matches.

### The provenance line, and the declarations under it

Roll the line in `<Addon>/CLAUDE.md` to the resolved tag, and write or keep the declarations as the next non-blank lines under it:

> Bundles [LibKa0s](https://github.com/tusharsaxena/LibKa0s) v*X.Y.Z* (MIT).
> LibKa0s icons: *name, name, …* (or `none.`, or `all (<chooser>).`)
> LibKa0s sounds: *pack, …* (only when the addon ships a pack; no line means none)
> LibKa0s forever: `yes.` or `no.` (from the tag that ships `LibKa0sForever.xml`; no line means no)

The `LibKa0s forever:` line is written, or kept, directly under the icons line (under the sounds line when there is one) with the value 3k settled, in this same commit. Write it even when the value is `no`, so the next reader sees a decision rather than a default. A tag without `LibKa0sForever.xml` gets no forever line.

Preserve the repo's existing phrasing and position if it already has a line; only the version moves. A provenance sentence that runs on into prose is split here (3i b), so the declaration has a line of its own. From v1.75.0 every consumer declares: the no-line state, gated as a whole-folder copy, is a transition that ends at the addon's re-vendor (`library-stack-§7`). `CLAUDE.md`, **never** `README.md` — the line answers "which LibKa0s does this build carry?", which is a maintainer's question on a page written for players, and the addon README carries no bundled-library inventory at all (`documentation-§1`, anti-patterns #58/#59). There is **no fallback**: `vendor_sync.lua` reads `CLAUDE.md`, and a line left in the README reads to it as no line at all.

**A leftover README line is removed here.** If the target still carries a provenance line in `README.md`, delete it while writing the correct one into `CLAUDE.md`, and **announce the removal**. `/dev-copilot:sync-docs` nominally owns that migration, but leaving both produces the half-migrated two-lines-that-can-disagree state, and this command is the one holding the correct version at that moment. Remove **only** the line just superseded; touch nothing else in the README apart from the credits below.

### Credits

Read which icon sets ship after the prune: unprefixed names are Open Iconic, `ph:` is Phosphor, `gi:` is Game-icons, and `all` ships all three. Then make the README's `## Credits` agree with `documentation-§1` item 12:

- **Game-icons, wherever any `gi:` icon ships: MUST.** The set's name, CC BY 3.0, the link to <https://game-icons.net>, the authors of the marks that ship (`Media.IconAuthor(name)` per icon, or `game-icons/AUTHORS.txt` in full for `all`), and the note that the marks were modified (rasterized, background removed, recolored).
- **Each MIT set that ships (Open Iconic, Phosphor): SHOULD**, with its author, license and link.
- **A set the prune removed loses its credit line** in this commit.
- Credit goes to **sets**, never to `LibKa0s` as a library (anti-pattern #58).
- `## Credits` stays the **last** section, after `## Version History`.

Announce the edit, and run the de-AI pass over the README lines it touched (`documentation-§1`). This is the one README edit this command makes beyond removing a superseded provenance line. The rest of the README's shape, and the Credits check between re-vendors, are `/dev-copilot:wow-readme`'s (`commands/wow-readme.md`), the one home for the README rules.

**Dead stub mirrors.** A library-absent stub in the addon that mirrors a `__` member the tag removed is dead code (`library-stack-§7`, the narrowed `__` clause). At v1.75.0 that member is `__releaseChrome`, which the addons mirror in `settings/OptionsSetup.lua`:

```sh
grep -rn '__releaseChrome' <Addon> --include='*.lua' --exclude-dir=libs --exclude-dir=_kit
```

Remove the mirror, and any test asserting it, in Step 4's commit (the KickCD M4-09 precedent). A comment that only lists the member's name among removed ones is history, not a mirror; leave it.

### Gate, then commit

```sh
cd <Addon> && ~/.claude/dev-copilot/bin/ka0s-bounded luacheck . && ~/.claude/dev-copilot/bin/ka0s-bounded lua tests/run.lua
```

Both green — including `tests/test_vendor_sync.lua`, which is the case this whole step exists to satisfy — before anything else happens. Red **stops the run** with the output shown; this command does not fix unrelated red (`run-tests` owns that). A missing tool is a **stated skip**, never an inferred pass and never a fabricated number.

Note that `luacheck`'s figure is scoped by `.luacheckrc`'s `exclude_files`, which in a consumer usually excludes `libs/` and `tests/_kit/`. A clean run only means something if the files carrying the seam are inside the checked set — confirm that before reading 0/0 as a clean adoption.

Then **one commit**, carrying together: both payloads as they stand after the prunes, the `CLAUDE.md` lines (provenance, the icons declaration and the forever line), the TOC lines 3k settled, any provenance split (3i b), the 3g and 3j blockers' fixes, the dead stub mirrors and the credits. The atomicity is required upstream and the consumer's own gate fails a split. Commit style per this collection: terse capitalized imperative subject, no Conventional-Commits prefix, `Co-Authored-By: Claude …` trailer.

**Never push.** Push is `/dev-copilot:finalize`'s job, and `commit.md`'s hard rule stands.

### A tag that moved before it was pushed (a refresh)

The case: the provenance tag already equals the newest tag, yet the payload diffs are not clean, and

```sh
git -C ../LibKa0s ls-remote --tags origin <tag>
```

prints nothing. That is a local-only tag that was moved on a run branch before its release was pushed (a cross-repo run's `RV2` refresh items). It is a **refresh**, not a 3a disagreement.

- Re-copy, re-prune and re-gate exactly as above.
- Write **no** new bundle folder. Add `06_REFRESH_<n>.md` to that tag's existing bundle, holding the old and new `git -C ../LibKa0s rev-parse <tag>^{commit}`, the per-file minor delta between the two commits (3c's loop, run against each commit), and the gate's figures. Leave line 1 of `01_DELTA.md` alone, so Step 0 and the audit's re-vendor check stay correct.
- A pushed tag is never moved. A new tag is a new re-vendor, with a new bundle.

## Step 5 — Work out the candidates → `02_CANDIDATES.md`

Three sources, in this order. **Never from memory, and never from an API document's summary paragraph.** When a cross-repo run's bundle pre-decides the adoptions (its `items.tsv`), record each one as decided in `03_DECISIONS.md`, with the bundle as its source, and do not re-interview.

```sh
git -C ../LibKa0s log --oneline <base>..<new>   # <base> from 3a, never the library's previous tag
```

- the `CHANGELOG.md` version blocks in that range — each release block names every file's new minor and says what changed;
- the `Since` markers in `LibKa0s/docs/api/<Major>/version-<minors>-docs.md` for **every major whose minor moved**. That directory is the source of truth for every public contract, versioned by folder precisely because different consumers run different versions at the same time. Read the document for the **new** version and the one the addon was on, and diff the surfaces.

Every item lands in exactly one of three classes, and only two of them are candidates. **A contract change 3g already classed as a blocker is in none of them**: it was resolved in Step 4's commit or the run stopped before the copy, and re-offering it here would ask the user to approve something that is not optional.

**A. Reached you on the re-vendor alone.** No host change required. Recorded as *delivered*, not offered. The worked example is v1.10.2's `PerfPanel` close-button fix: `addonName` joins the descriptor as optional and falls back to `name`, and every host in the collection already passes its folder name as `name` — so the fix reaches an unmodified consumer on the copy. Getting this class wrong in the offering direction wastes the user's decision on work already done.

**B. Host change required.** A new descriptor field, a new public surface, a new row type, a new seam to call. **A candidate.**

**C. Whole-module adoption.** A major in the payload this addon does not consume at all (Step 3e). **A candidate**, with a heavier blast radius — and carrying the addon's **own recorded reason for declining**, if one exists. Search its issue store and its `docs/` before offering it:

```sh
gh issue list --search "LibKa0s" --state all --json number,title,state,labels
grep -rn 'LibKa0s' <Addon>/docs --include='*.md' | grep -iE 'declin|not adopt|no combat|exempt'
```

A structural refusal — the way `BankLedger` declines Perf because its capture engine never runs in combat and every bucket would read `0.000` by construction — is **settled**, not re-litigated every release. Report it as settled and move on unless the new version changes the premise, in which case say precisely which premise moved.

Each candidate carries:

- what it is, in one line;
- **evidence as `file:line`** into the API document or the changelog block;
- the files in this addon it would touch;
- a **recommendation** with its reasoning;
- its blast radius — additive, or does it replace code the addon currently owns and ships?

That last one matters more than it looks. A capability you **add** cannot regress: nothing was deleted, no existing test could break, the whole risk lives in code that did not exist yet. A module that **replaces** what the host owns means deleting real files and rewiring what survives onto a library seam through an adapter you write — and every deletion is a chance to change rendered output, lose a behavior nobody wrote a test for, or silently drop a schema row. Say which kind each candidate is.

## Step 6 — Interview → `03_DECISIONS.md`

One candidate at a time, with its evidence in front of the user. **Order: fixes a live defect → closes a recorded gap → new capability**, ties broken by smallest blast radius first.

**Say up front, before the first question, that a decline is recorded as a public GitHub issue.** The user should hear that from this command, not discover it from a notification.

Three outcomes:

| Outcome | What it means | What is recorded |
|---|---|---|
| **adopt** | Implement it in this run | Goes to Step 7 |
| **not now** | Worth doing, not today | `state:triaged` issue with a severity |
| **never** | Structurally wrong for this addon | `state:will-not-do` issue with a severity |

Write each decision to `03_DECISIONS.md` **as it lands, not batched at the end**, so an interrupted run leaves a record of what was actually decided.

**An early stop leaves the remaining candidates undecided and untouched.** Silence is never adoption. Nothing the user never saw is implemented, and nothing un-shown is filed as a decline either — an unreached candidate is reported as unreached.

If the user cannot tell which of *not now* and *never* they mean, **ask again** rather than guess. A `will-not-do` on something they actually wanted loses real work; a `triaged` on something structurally impossible means re-declining it every release.

### Filing the declines

Through the `gh issue` subcommands the collection uses — `gh issue create`, `gh issue edit`, `gh label create --force`. **Never `gh api graphql`**, and never a hand-rolled GraphQL query; `gh api repos/{owner}/{repo}/issues` is the only acceptable REST fallback.

Every issue carries exactly **two labels that are the data**: one `state:` and one `severity:`. The title carries neither — no `[status]` prefix, no severity word. The body carries the rationale, the evidence `file:line`, and the library version the candidate came from, so a later run can tell a settled decline from a stale one.

`gh` is load-bearing for this step. Absent or unauthenticated, record the decision in the bundle and **report the unfiled issue** — do not degrade silently, and do not write a local ledger file instead (`docs/pending/LEDGER.md` is retired and no spec may recreate it).

## Step 7 — Plan and implement → `04_EXECUTION_PLAN.md`

Write the plan before touching code. Per adopted candidate it names: the files it touches, the **characterization test written before** anything untested is modified, the assertion that actually proves the change, and the commit boundary.

**The assertion standard is "does this render the same bytes", not "does this still run."** A test that passed before and after proves nothing if the code path moved. The divergences that matter here fail **silently and only in-game** — color codecs, EditBox-versus-Dropdown dispatch, `hasAlpha`, an unknown `row.type` dropping one row from a page — and none of them appear headless unless the assertion is written. Write it.

Then implement, **one candidate at a time**: test, then code, then `luacheck` + `lua tests/run.lua` green (both through `~/.claude/dev-copilot/bin/ka0s-bounded`), then **its own commit**. A candidate whose suites go red is rolled back to its own commit boundary and reported; it does not block the candidates after it.

Fences, all five of which hold on every candidate:

- **`libs/`, `Libs/` and `tests/_kit/` are read-only.** The only writes this command makes to either are the copy in Step 4, which replaces them wholesale from the tag, and the declaration-driven prune of `libs/LibKa0s/media/icons/` by the tag's own `tools/prune-icons.lua` (Step 4, and again in a candidate commit under the last fence below, after re-copying `media/icons` from the extract). A defect found in either payload is an **`[upstream]` finding**: report it, stop that candidate, fix it in the library repo, bump the file's LibStub minor, re-vendor the whole folder. A local patch is reverted silently by the next copy and the behavior comes back as a regression with **no cause in the consumer's history**.
- **Setup files hold a descriptor plus a degradation stub, and nothing else.** The shared subsystems — chat printer, debug console, options toolkit, slash dispatcher, perf harness, test framework, media library — are **consumed, not written**. Anything genuinely missing goes upstream as an **additive** field, not worked around in the host. The rule of thumb that has held: one host's misfit is a setup-file concern; two is a library gap.
- **No behavior change inside a mechanical diff**, no body dumped into a nameless helper (anti-pattern #52), no dispatch table built inside the function it serves.
- **Every close control goes through the one wrapper that supplies the addon's folder name.** A bare two-argument `Core.MakeCloseButton(frame, Hide)` is a defect on sight (`standalone-windows`, `debug-logging-§12`, anti-pattern #65) — it produces a perfectly good button, no layer errors, no suite goes red, and the only witness is somebody looking at two windows side by side. That defect has shipped twice upstream; do not let an adoption reintroduce it.
- **A candidate that draws a new catalog name declares it in its own commit.** Add the name to the `LibKa0s icons:` line, re-copy `<scratch>/LibKa0s/media/icons/.` into the addon and re-run the prune. A name the folder no longer holds is refused by the prune, and the gate fails a declared-but-missing icon, so neither half can be skipped.

**Never push.**

## Step 8 — Summarize → `05_SUMMARY.md`, and report in chat

Both carry the same facts:

- the tag moved from → to, with the base 3a took from the provenance line, and the per-file minor table;
- any consolidated span bundle 3h wrote, by folder and tag count, and any base correction 3a recorded;
- what reached the addon **for free** (class A) — this is the part that is invisible otherwise;
- any **contract blocker** 3g found, both documents' lines, and how it was resolved — or that the run stopped before the copy because it was not;
- the `LibKa0s icons:` line written or kept, the prune's removed count by set, and any provenance split;
- the `LibKa0s forever:` line written or kept (or that the tag predates `LibKa0sForever.xml` and 3k was skipped), the Forever files pruned by name, and each TOC's `LibKa0sForever.xml` line added, kept or removed;
- the README credit lines added or removed, and the dead stub mirrors removed;
- any refresh file (`06_REFRESH_<n>.md`) written into an existing bundle;
- what was **adopted**, with each commit;
- what was **declined**, why, and its issue number;
- what was **skipped or unreached**, and why;
- the suite results at each gate, with any tool that was skipped named as skipped.

The bundle lives at `<Addon>/docs/revendor/<YYYY-MM-DD>-v<new>/`, named for the tag it vendored (a consolidated span bundle from 3h sits beside it under its own two-tag name), and is **frozen**: a later run makes a new folder, and the difference between two folders is the record of what moved. `/dev-copilot:wow-harvest-standards` reads these as evidence — never edit a past bundle, and never rewrite one whose notation the standard has since retired. It records what was true against the library of *its* date, which is what a dated artifact is for.

In a multi-repo run, print a per-repo summary as each repo finishes rather than one at the end, and a final roster line saying which repos completed, which were skipped, and which the user stopped.

## Orchestrated mode

`orchestrated` in the arguments means an orchestrator's chain runs this command in a subagent, for one addon. Read *Orchestrated mode* in `<root>/orchestration/CONTRACT.md` (`<root>` is the detector's `root=`) and follow it; this section says what it means here. Running the orchestrator is the owner's ask for local commits on the work branch, never for a push. Without the word, nothing in this section applies, and the interview of Step 6 stays.

**Does the last run still hold?** The step holds when the vendored tag is the newest one and no answer is waiting, a refusal still to be written down included (`prerelease.py holds --step libka0s`). When the tag is current but an answer is waiting, skip Steps 2 to 5 and go straight to the answers below.

**Step 0** runs once for the whole roster, in the main session, before the chain starts. Here run its comparison for this addon alone, because 3a's correction paragraph needs it.

**Steps 1 to 4 are routine.** They run without a question, with these changes:

- The payload always comes from the tag, whatever state the library checkout is in. Read `../LibKa0s` only through `git archive` and `git show`. If `git archive` fails, return `failed`.
- Draft `01_DELTA.md` in the scratchpad and `cp` it into the bundle once nothing stops the copy. The addon then never holds a delta for a tag it did not take.
- **A 3g or 3j blocker with one right fix** is fixed in Step 4's commit, as by hand. **A blocker whose fix needs a decision** stops before the copy: save it as a question (`kind: other`, so the answer comes back to this step, `blocks_release: true`), quote both versions of the contract in it, commit the attempt file, and return `failed`.
- **The `LibKa0s icons:` line (3i).** An existing line that the evidence supports is kept without asking. When the evidence says it should change, that is a question (`LIB:icons`, `kind: other`, `blocks_release: true`), with `file:line` for each name, and the copy goes ahead on the line as it stands. With **no line at all** there is nothing to prune to: copy nothing, ask for the line, and return `done`. The re-vendor waits for the answer.
- **The `LibKa0s forever:` line (3k).** An existing line that the evidence supports is kept without asking. No line and no evidence for `yes` is written as `no`, as by hand. Every other case is a question (`LIB:forever`, same fields). Under `no` with code that reads a Forever-only member, copy nothing and wait for the answer, because the prune would break the addon. A `refused` line, and a library defect that 3k reports as `[upstream]`, return `failed`.
- **A prune refusal, a payload that did not land or a red gate** returns `failed` with the output, with the edits left in the tree and listed.
- The commit of Step 4 goes in as written, with the chain's trailer.

**Step 6 becomes questions.** Work out the candidates (Step 5), then save each one instead of interviewing:

- `kind: library-feature`; `id: LIB:<Major>:<surface>`, with no tag in it, so the same feature keeps its id at the next tag. `changes_files` is true, `blocks_release` is false.
- Give the evidence `file:line`, the files it would touch, the blast radius and the recommendation. Name any new icon the feature declares.
- **Say in the question that "not now" and "never" are filed as a public GitHub issue**, and that "leave" files nothing.
- Class A items are reported as delivered, never asked. A settled refusal is not asked again unless its premise moved.

**The bundle stays open until its questions are answered.** This pass writes `01_DELTA.md`, `02_CANDIDATES.md`, `03_DECISIONS.md` with every candidate marked `asked`, and `05_SUMMARY.md`. The pass that carries the answers out completes `03_DECISIONS.md` and `05_SUMMARY.md` and adds `04_EXECUTION_PLAN.md`, in that same folder. After that it is frozen like every other.

**Answers.** Take the ones filed under this step:

- **A blocker, or a declaration line** → carry it out in the re-vendor it was holding up. For a changed icons or forever line on a payload that is already current, that is the line, the re-copied files (`media/icons`, or the files 3k (a) lists), the prunes, the TOC lines, the credits and the gate, in one commit.
- **An accepted feature** → Step 7 as written, even when the vendored tag is already the newest: the characterization test, the code, the green gate, one commit each. The commit also marks the answer applied.
- **An accepted feature that goes red** → take back your own edits for it by editing the files. Never use reset, checkout or stash. Keep the diff in the scratchpad, leave the answer unapplied, say what failed, and go on to the next.
- **"Not now" or "never"** → record it in `03_DECISIONS.md` and mark it applied (`questions applied`), so that it stays refused. **Never file the issue here.** The main session files it, in the form *Filing the declines* gives, once the owner has ruled. List each one to file in `summary`.
- **"Leave"** → record it as left. Nothing is built and nothing is filed.

Smoke rows an adoption adds have a blank Result, are listed under `owner_only`, and are never marked by you.
