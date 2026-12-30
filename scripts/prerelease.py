#!/usr/bin/env python3
"""The mechanical facts behind /dev-copilot:wow-release-checklist, as JSON (releasing-§2, §3), and the
exact questions a release asks.

Usage: prerelease.py [--repo <addon checkout>] [--roster <ADDONS.md>]
                     [--libka0s-remote <url or path>] [--standard-version X.Y.Z | --standard-url <url>]
                     [--no-network]
       prerelease.py ready --repo P [--version X.Y.Z] [--after-bump]     exit 0 `ready`, 1 `not ready` + reasons
       prerelease.py holds --repo P --step ID                            exit 0 `holds`, 1 the reason it does not
       prerelease.py state --repo P                                      one word, then a reason line
       prerelease.py readme-after-bump --repo P --version X.Y.Z [--date D]   the whole README
       prerelease.py smoke-dirt --repo P                                 exit 0 when only the owner's results changed
       prerelease.py questions add|answer|applied|list --repo P ...      (questions --help gives the forms)
       prerelease.py waive --repo P --id B11 --reason "..."
       prerelease.py set-version --repo P --version X.Y.Z [--notes "..." | --notes-file F]
       prerelease.py set-interface --repo P [--retail N] [--forever N] [--by owner|command]

Without a subcommand it is read-only: it runs git reads and, unless --no-network, one `git ls-remote`
(the newest LibKa0s tag) and one HTTP GET (the standard's index title). It answers the checks a script
can answer the same way every time; the judgment calls (doc drift, the CurseForge page, the upgrade
test, the bugs, whether a diff touches a hot path) stay in the command. Every section is computed from
HEAD, not the working tree (the release is cut from HEAD; a dirty tree is releasing-§2.B1's business,
read without the check's own docs/pre-release-checklist/ record). A section that cannot be computed
carries "error" instead of guessing.

`ready`, `holds` and `state` are reads too; `ready` also asks origin and `gh`. Anything they cannot read
counts as "no", never as "yes". `questions`, `waive`, `set-version` and `set-interface` are the only
writers of docs/pre-release-checklist/attempt.json, and write nothing else. Nothing here ever fetches,
commits, tags or pushes.

Exit 0 with the JSON on stdout; exit 2 when --repo is not a git checkout with a root TOC, or when a
subcommand's input cannot be used.
"""

import argparse
import datetime
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import roster_clients  # noqa: E402  (same folder; the plugin cache runs it from there too)

LIBKA0S_REMOTE = "https://github.com/tusharsaxena/LibKa0s"
STANDARD_URL = ("https://raw.githubusercontent.com/tusharsaxena/WowAddonStandards/master/"
                "standards/STANDARDS.md")
SMOKE = "docs/smoke-tests.md"
PERF_DIR = "docs/perf-analysis"
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
RELEASE_TAG = re.compile(r"^(\d+\.\d+\.\d+)-release$")

# A smoke check id: THEME-<n>, the theme possibly hyphenated (SM-CT-LG-3), the number possibly
# suffixed (PANEL-12a) and possibly run into a capital letter prefix (SM-CT-L12, SM-CT-RM94).
ID = r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-[A-Z]*\d+[a-z]?"
CHECK_START = re.compile(r"^\s*(?:[-*]\s+)?\*\*(%s)\b" % ID)
TABLE_ROW = re.compile(r"^\|\s*(%s)(?:\s*\([^|]*\))?\s*\|" % ID)
ARTICLE_BEFORE = re.compile(r"\b(?:the|a|an|its|each|this|that)\s+(?:\*\*)?$", re.I)
RESULT = re.compile(r"(?<!`)\bResult(?:\s*\(([^)]*)\))?\**:\**[ \t]*(.*)$")
HEADING = re.compile(r"^#{1,6}\s")
RESULT_HEADER = re.compile(r"\bresults?\b", re.I)
TABLE_SEPARATOR = re.compile(r"^\s*\|[\s:|-]*-[\s:|-]*\|?\s*$")
# A Result value wrapped onto the next line starts the way a recorded result does (one of the four
# states' opening words of releasing-§2, *A `Result:` line's state*, an owed mark or a date), after
# optional markdown and a client label; any other line under an empty Result (a note, a history line,
# an amendment) leaves the Result blank.
RESULT_VALUE_START = re.compile(r"^\s*[*_`]*\s*(?:(?:Retail|Forever)\s*:\s*[*_`]*\s*)?"
                                r"(?:pass(?:ed)?|owner reported pass|ruled passed|fail(?:ed)?|"
                                r"retired|superseded|pending|owed|not (?:yet )?run|\d{4}-\d{2}-\d{2})\b",
                                re.I)
# releasing-§2, *A `Result:` line's state*: read case-insensitively after optional markdown and an
# optional client label (`Retail:` or `Forever:`, B7), the text's opening words give exactly one of
# four states; anything else is blank.
RESULT_MARKUP = re.compile(r"^[\s*_`]+")
CLIENT_LABEL = re.compile(r"(?<![\w-])(Retail|Forever)\s*:", re.I)
STATE_OPENINGS = (
    ("cleared", re.compile(r"^(?:passed|pass|owner reported pass|ruled passed)\b", re.I)),
    ("failed", re.compile(r"^(?:failed|fail)\b", re.I)),
    ("retired", re.compile(r"^(?:retired|superseded)\b", re.I)),
)
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
# A check's id line marking it retired or superseded: the word capitalized, at the start of the line's
# text or after an opening mark (`(`, `*`, `;`, a full stop), and followed by what a retirement note
# says next (a date, "by", "in", a bracket or punctuation), so "Retired reset words answer" (a live
# check's title) and "a superseded, capped drum" (a step's wording) are not marks.
RETIRED_MARK = re.compile(r"(?:^|[(*;.]\s*)(?:(?:Retired|RETIRED)(?=\s*(?:\d{4}-|by\b|in\b|\(|:|,|\.|$))"
                          r"|Superseded(?=\s*(?:by\b|\(|:|,|\.|$)))")

HOT_MARKERS = [
    ("OnUpdate", re.compile(r"OnUpdate")),
    ("combat log", re.compile(r"COMBAT_LOG_EVENT|CombatLogGetCurrentEventInfo")),
    ("UNIT_SPELLCAST_*", re.compile(r"UNIT_SPELLCAST_[A-Z_]+")),
    ("UNIT_AURA", re.compile(r"UNIT_AURA")),
    ("unit health/power/absorb", re.compile(r"UNIT_(?:HEALTH|POWER\w*|ABSORB\w*|MAXHEALTH)")),
    ("tooltip fill", re.compile(r"OnTooltipSet\w+|TooltipDataProcessor|AddTooltipPostCall|"
                                r"OnTooltipCleared")),
]

# A file named for a debug or diagnostic mode (a debug log and its timing watch, a probe, a perf run's
# panel, sampler or verbs): a hint for B11's reader, who judges a handler that runs only while such a
# mode is on as not a hot path (releasing-§2.B11). The judgment stays with the reader.
DEBUG_NAMED = re.compile(r"debug|diagnos|probe|perf(?:panel|sampler|commands|run)", re.I)

SCHEMA_LITERAL = re.compile(r"NS\.SCHEMA_VERSION\s*=\s*([^\s-][^\n]*?)\s*(?:--.*)?$")
MIGRATION_STEP = re.compile(r"\b\w*[Mm]igrations?\w*\s*\[\s*\d+\s*\]\s*="
                            r"|\{\s*from\s*=\s*\d+\s*,\s*to\s*=\s*\d+"
                            r"|\{\s*to\s*=\s*\d+"
                            r"|\b(?:CURRENT_DB_VERSION|SCHEMA_VERSION|SchemaVersion)\s*=\s*\d+")
STEP_TO = re.compile(r"\{\s*to\s*=\s*(\d+)")
DEFAULT_KEY = re.compile(r"^\s*\[?[\"']?([A-Za-z_]\w*)[\"']?\]?\s*=")

# Major: in the subject, the words (unless negated: "no breaking change"); in the body, only a
# conventional footer at a line's start, since a body describes ("with the breaking change written
# down", "No new user features, no breaking changes").
MAJOR_WORDS = re.compile(r"\bBREAKING\b|breaking changes?|^\w+(?:\([^)]*\))?!:", re.I)
MAJOR_NEGATED = re.compile(r"\b(?:no|not an?|non|without)[\s-]+$", re.I)
MAJOR_FOOTER = re.compile(r"^BREAKING(?:[ -]CHANGE)?:", re.M)
# Minor: the verbs that name something new. Nouns alone (setting, option, picker, toggle) are not
# enough: "open timers on the preset picker" and "the first-run skin picker ... leave the login" are
# a debug timer and a perf change, and an added setting shows as an added defaults key anyway.
MINOR_WORDS = re.compile(r"\b(?:add|adds|added|adding|new|feature|introduc\w*|support(?:s|ed)? for|"
                         r"port(?:ed)? to)\b", re.I)
PATCH_WORDS = re.compile(r"\b(?:fix|fixes|fixed|hotfix|bug|re-?vendor\w*|interface bump|wording|typo|"
                         r"revert\w*)\b", re.I)
ID_PREFIX = re.compile(r"^(?:[A-Za-z0-9][A-Za-z0-9_.#-]*(?:\s*\+\s*[A-Za-z0-9][A-Za-z0-9_.#-]*)*)\s*:\s+")


# ----------------------------------------------------------------------------------------- git

def git(repo, *args, ok=(0,)):
    """stdout of a git command in repo (text, universal newlines), or None on failure."""
    try:
        r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode in ok else None


def git_lines(repo, *args):
    out = git(repo, *args)
    return [] if out is None else [l for l in out.splitlines() if l.strip()]


def show(repo, ref, path):
    return git(repo, "show", "%s:%s" % (ref, path))


def vkey(v):
    m = SEMVER.match(v or "")
    return tuple(int(x) for x in m.groups()) if m else None


def bump(version, level):
    k = vkey(version)
    if not k or level not in ("major", "minor", "patch"):
        return None
    if level == "major":
        return "%d.0.0" % (k[0] + 1)
    if level == "minor":
        return "%d.%d.0" % (k[0], k[1] + 1)
    return "%d.%d.%d" % (k[0], k[1], k[2] + 1)


# ---------------------------------------------------------------------------------- sections

# The check's own record (releasing-§2, *The record*, standard v2.140.0): written by the command into
# the tree it checks, so B1's clean-tree read leaves it out and lists it apart.
RECORD_DIR = "docs/pre-release-checklist/"


def branch_state(repo):
    default = (git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD") or "").strip()
    default = default.split("/", 1)[1] if "/" in default else (default or "master")
    upstream = (git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}") or "").strip()
    out = {
        "current": (git(repo, "branch", "--show-current") or "").strip(),
        "default": default,
        "dirty": git_lines(repo, "status", "--porcelain", "--", ".", ":!" + RECORD_DIR),
        "record": git_lines(repo, "status", "--porcelain", "--", RECORD_DIR),
        "upstream": upstream or None,
        "ahead": None,
        "behind": None,
        "note": "ahead/behind are as of the last fetch; the command fetches first",
    }
    if upstream:
        counts = (git(repo, "rev-list", "--left-right", "--count", "HEAD...@{u}") or "").split()
        if len(counts) == 2:
            out["ahead"], out["behind"] = int(counts[0]), int(counts[1])
    return out


def last_tag(repo):
    """The newest <X.Y.Z>-release tag reachable or not, by version order (releasing-§2 terms)."""
    tags = [t for t in git_lines(repo, "tag", "--list", "*-release") if RELEASE_TAG.match(t)]
    if not tags:
        return None
    tag = max(tags, key=lambda t: vkey(RELEASE_TAG.match(t).group(1)))
    commit = (git(repo, "rev-list", "-n", "1", tag) or "").strip()
    date = (git(repo, "log", "-1", "--format=%cs", commit) or "").strip()
    return {"name": tag, "version": RELEASE_TAG.match(tag).group(1), "commit": commit, "date": date,
            "ancestor_of_head": is_ancestor(repo, commit, "HEAD")}


def is_ancestor(repo, older, newer):
    try:
        return subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", older, newer],
                              capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def toc_files(repo):
    return sorted(p for p in git_lines(repo, "ls-tree", "--name-only", "HEAD")
                  if p.lower().endswith(".toc"))


def toc_field(text, field):
    m = re.search(r"^##\s*%s:\s*(.*?)\s*$" % re.escape(field), text or "", re.M)
    return m.group(1) if m else None


def _strip_markup(text):
    return RESULT_MARKUP.sub("", text or "")


def _part_state(text):
    t = _strip_markup(text)
    for state, opening in STATE_OPENINGS:
        if opening.match(t):
            return state
    return "blank"


def client_parts(value):
    """[(client, text)] when a Result's text opens with a client label (`Retail: pass ...; Forever:
    pass ...`, releasing-§2.B7's one-line shape), one part per label; [] otherwise."""
    v = _strip_markup(value)
    labels = list(CLIENT_LABEL.finditer(v))
    if not labels or labels[0].start() != 0:
        return []
    parts = []
    for i, m in enumerate(labels):
        end = labels[i + 1].start() if i + 1 < len(labels) else len(v)
        parts.append((m.group(1).capitalize(), v[m.end():end].strip(" \t;,|")))
    return parts


def combine_states(states):
    """One state for several: failed, then blank, wins; all retired is retired; else cleared."""
    if not states:
        return "blank"
    for s in ("failed", "blank"):
        if s in states:
            return s
    return "retired" if all(s == "retired" for s in states) else "cleared"


def classify_result(value):
    """cleared | failed | retired | blank, from a Result line's text, by releasing-§2's *A `Result:`
    line's state*. A line holding a part per client is read part by part, and is cleared only when
    each part is."""
    parts = client_parts(value)
    if parts:
        return combine_states([_part_state(text) for _, text in parts])
    return _part_state(value)


def result_date(value):
    """The line's date: the first YYYY-MM-DD on it (releasing-§2), or None."""
    m = DATE.search(value or "")
    return m.group(1) if m else None


def result_row(label, value):
    value = (value or "").strip()
    row = {"label": label, "value": value, "state": classify_result(value), "date": result_date(value)}
    parts = client_parts(value)
    if parts:
        row["clients"] = [{"client": c, "state": _part_state(t), "date": result_date(t)}
                          for c, t in parts]
    return row


def result_columns(cells):
    """[(index, label)] for each header cell naming a result: `Result` (label None), `Retail result`
    (label `Retail`)."""
    cols = []
    for i, c in enumerate(cells):
        if RESULT_HEADER.search(c):
            label = RESULT_HEADER.sub("", c).strip(" *_:-") or None
            cols.append((i, label))
    return cols


def parse_smoke(text):
    """{id: {"line": n, "opening": text, "retired_mark": bool, "results": [result_row]}} in file
    order. `opening` is the line that opens the check with its Result text taken out, so an edit to
    the Result alone leaves it unchanged. A bullet's `Result:` whose value wraps to the next line
    takes that line as its value."""
    checks = {}
    order = []
    current = None
    result_cols = None
    pending = None  # a Result with an empty value, waiting for a continuation line

    def start(cid, n, line, opening):
        if cid not in checks:
            order.append(cid)
            checks[cid] = {"line": n, "opening": opening.strip(),
                           "retired_mark": bool(RETIRED_MARK.search(line)), "results": []}

    lines = (text or "").splitlines()
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if line.startswith("|"):
            pending = None
            # split on unescaped pipes only: a `\|` inside a cell is text (KickCD SREV-1)
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            # A header is the row above the |---| separator; a body row naming a result in its text
            # is not one.
            header = n < len(lines) and TABLE_SEPARATOR.match(lines[n]) and not TABLE_ROW.match(line)
            cols = result_columns(cells) if header else []
            if header:
                result_cols = cols or None
                current = None
                continue
            m = TABLE_ROW.match(line)
            if m and result_cols is not None:
                cid = m.group(1)
                result_at = {i for i, _ in result_cols}
                start(cid, n, line, "|".join("" if i in result_at else c for i, c in enumerate(cells)))
                for i, label in result_cols:
                    value = cells[i] if i < len(cells) else ""
                    checks[cid]["results"].append(result_row(label, value))
                current = None
            continue
        result_cols = None
        if not line.strip() or HEADING.match(line):
            pending = None
            if HEADING.match(line):
                current = None
            continue
        m = CHECK_START.match(line)
        # step text naming "the Result:" (write the figures in the Result: ...) is not a Result line
        hits = [h for h in RESULT.finditer(line) if not ARTICLE_BEFORE.search(line[:h.start()])]
        if m:
            pending = None
            current = m.group(1)
            start(current, n, line, line[:hits[0].start()] if hits else line)
        if current is None:
            continue
        if pending is not None and not m and not hits and RESULT_VALUE_START.match(line):
            pending.update(result_row(pending["label"], line))
            pending = None
            continue
        pending = None
        for rm in hits:
            row = result_row(rm.group(1), rm.group(2))
            checks[current]["results"].append(row)
            pending = row if not row["value"] else None
    return {cid: checks[cid] for cid in order}


def added_lines(repo, base, path):
    """The HEAD-side line numbers git diff base..HEAD adds to path."""
    out = git(repo, "diff", "-U0", "--no-color", "%s..HEAD" % base, "--", path) or ""
    added = set()
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", out, re.M):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        added.update(range(start, start + count))
    return added


def check_state(check):
    """cleared | retired | failed | blank | no-result-line. A check is cleared only when every
    Result line is cleared or retired (releasing-§2). A check with no Result line is
    no-result-line even when its id line marks it retired (`retired_mark`): the standard reads a
    retirement from a Result line only, so such a check blocks (B8) or warns (W1) until it gets
    `Result: retired`."""
    states = [r["state"] for r in check["results"]]
    if not states:
        return "no-result-line"
    return combine_states(states)


def id_in_text(cid, text):
    """True when the smoke id appears in text as a whole id (not inside a longer one)."""
    return re.search(r"(?<![A-Za-z0-9-])%s(?![A-Za-z0-9])" % re.escape(cid), text) is not None


def smoke_section(repo, tag):
    text = show(repo, "HEAD", SMOKE)
    if text is None:
        return {"file": SMOKE, "error": "no %s at HEAD" % SMOKE}
    checks = parse_smoke(text)
    old = {}
    old_text = ""
    added = set()
    if tag:
        old_text = show(repo, tag["name"], SMOKE) or ""
        old = parse_smoke(old_text)
        added = added_lines(repo, tag["name"], SMOKE)
    since, older = [], []
    for cid, c in checks.items():
        state = check_state(c)
        reason = None
        if not tag:
            reason = "no release tag"
        elif cid not in old and not id_in_text(cid, old_text):
            # releasing-§2: new means the id is absent from the tag's file. An id the tag's
            # file carries in a shape the parser does not read (a table with no Result
            # column) is not new.
            reason = "new since tag"
        elif cid in old and c["line"] in added and c["opening"] != old[cid]["opening"]:
            # An opening line whose only change is its Result text is not new (releasing-§2).
            reason = "id line changed since tag"
        row = {"id": cid, "line": c["line"], "state": state, "results": c["results"]}
        if c["retired_mark"] and state == "no-result-line":
            row["retired_mark"] = True
        if reason:
            row["why"] = reason
            since.append(row)
        elif state not in ("cleared", "retired"):
            older.append(row)
    return {
        "file": SMOKE,
        "checks": len(checks),
        "since_tag": since,
        "blocking": [r["id"] for r in since if r["state"] not in ("cleared", "retired")],
        "older_open": [r["id"] for r in older],
        "note": "States are releasing-§2's (cleared, failed, retired, blank) read from each Result "
                "line's opening words. B8 blocks on blocking (every Result line cleared or "
                "retired); W1 lists older_open. A check with no Result line is no-result-line; "
                "retired_mark says its id line marks it retired, which counts only once a "
                "`Result: retired` line records it.",
    }


def libka0s_section(repo, remote, network):
    out = {"vendored": None, "line": None, "newest": None, "current": None}
    text = show(repo, "HEAD", "CLAUDE.md") or ""
    for n, line in enumerate(text.splitlines(), 1):
        m = re.search(r"Bundles \[LibKa0s\]\([^)]*\) v(\d+\.\d+\.\d+)", line)
        if m:
            out["vendored"], out["line"] = m.group(1), "CLAUDE.md:%d" % n
            break
    if out["vendored"] is None:
        out["error"] = "no `Bundles [LibKa0s](...) vX.Y.Z` provenance line in CLAUDE.md"
    if not network:
        out["newest_error"] = "not evaluated (--no-network)"
        return out
    try:
        r = subprocess.run(["git", "ls-remote", "--tags", "--refs", remote, "v*"],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        out["newest_error"] = "not evaluated: %s" % e
        return out
    if r.returncode != 0:
        out["newest_error"] = "not evaluated: git ls-remote %s failed: %s" % (remote, r.stderr.strip())
        return out
    versions = [m.group(1) for m in re.finditer(r"refs/tags/v(\d+\.\d+\.\d+)$", r.stdout, re.M)]
    if not versions:
        out["newest_error"] = "not evaluated: no vX.Y.Z tag at %s" % remote
        return out
    out["newest"] = max(versions, key=vkey)
    if out["vendored"]:
        out["current"] = out["vendored"] == out["newest"]
    return out


def fetch_standard_version(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        head = r.read(4096).decode("utf-8", "replace")
    m = re.search(r"Ka0s WoW Addon Standard \(v(\d+\.\d+\.\d+)", head)
    if not m:
        raise ValueError("no `Ka0s WoW Addon Standard (vX.Y.Z` title at %s" % url)
    return m.group(1)


def standard_section(repo, tocs, clients, version, url, network):
    readme = show(repo, "HEAD", "README.md") or ""
    claude = show(repo, "HEAD", "CLAUDE.md") or ""
    places = {
        "toc_x_standard": any(toc_field(show(repo, "HEAD", t), "X-Standard") for t in tocs),
        "readme_badge": bool(re.search(r"!\[Standard\]\([^)]*\)", readme)),
        "claude_md": "## Standards compliance (read first)" in claude,
    }
    expected = []
    if clients in ("retail+forever", "retail", "retail-pending"):
        expected.append("docs/midnight-quirks.md")
    if clients in ("retail+forever", "forever"):
        expected.append("docs/forever-quirks.md")
    quirks = []
    for path in ("docs/midnight-quirks.md", "docs/forever-quirks.md"):
        text = show(repo, "HEAD", path)
        row = {"file": path, "present": text is not None, "expected": path in expected
               if clients else None, "stamp": None}
        if text is not None:
            m = re.search(r"<!-- BEGIN VENDORED: (?:forever )?quirks catalog v(\d+\.\d+\.\d+)", text)
            row["stamp"] = m.group(1) if m else None
        quirks.append(row)
    out = {"places": places, "quirks": quirks, "current": None, "stamps_current": None}
    if version:
        out["current"] = version
    elif not network:
        out["current_error"] = "not evaluated (--no-network)"
    else:
        try:
            out["current"] = fetch_standard_version(url)
        except Exception as e:  # noqa: BLE001  (any fetch failure is "not evaluated", never a pass)
            out["current_error"] = "not evaluated: %s" % e
    if out["current"]:
        stamps = [q["stamp"] for q in quirks if q["present"]]
        out["stamps_current"] = bool(stamps) and all(s == out["current"] for s in stamps)
    return out


def dotted(number):
    n = int(number)
    return "%d.%d.%d" % (n // 10000, (n // 100) % 100, n % 100)


def interface_section(repo, tocs):
    rows = []
    for t in tocs:
        line = toc_field(show(repo, "HEAD", t), "Interface")
        nums = re.findall(r"\d+", line or "")
        rows.append({"file": t, "numbers": [int(x) for x in nums],
                     "clients": ["retail" if int(x) >= 100000 else "forever" for x in nums]})
    readme = show(repo, "HEAD", "README.md") or ""
    badges = []
    for m in re.finditer(r"!\[Interface\]\(https?://img\.shields\.io/badge/([A-Za-z_ %]+)-"
                         r"(\d+\.\d+\.\d+)-", readme):
        label = m.group(1)
        badges.append({"label": label, "version": m.group(2),
                       "client": "forever" if "forever" in label.lower() else "retail"})
    toc_dotted = {(c, dotted(n)) for r in rows for n, c in zip(r["numbers"], r["clients"])}
    badge_set = {(b["client"], b["version"]) for b in badges}
    return {"tocs": rows, "readme_badges": badges, "badges_match": bool(rows) and toc_dotted == badge_set,
            "note": "whether each number is the current Live one is judged by the command "
                    "(wow-bump-interface, clients-§1)"}


def version_section(repo, tocs, tag):
    toc = toc_field(show(repo, "HEAD", tocs[0]), "Version") if tocs else None
    at_tag = None
    if tag:
        at_tag = toc_field(show(repo, tag["name"], tocs[0]), "Version") if tocs else None
    readme = show(repo, "HEAD", "README.md") or ""
    top = top_date = None
    sec = re.search(r"^## Version History\s*$(.*?)(?=^## |\Z)", readme, re.M | re.S)
    if sec:
        for line in sec.group(1).splitlines():
            m = re.match(r"^\|\s*v?(\d+\.\d+\.\d+)\s*\|\s*([^|]*?)\s*\|", line)
            if m:
                top, top_date = m.group(1), m.group(2)
                break
    return {"toc": toc, "at_tag": at_tag, "readme_top": top, "readme_top_date": top_date}


def pkgmeta_ignores(text):
    ignores, inside = [], False
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if re.match(r"^ignore\s*:", line):
            inside = True
            continue
        if inside:
            m = re.match(r"^\s+-\s*(.+?)\s*$", line)
            if m:
                ignores.append(m.group(1).strip("\"'"))
            elif line.strip() and not line.startswith((" ", "\t")):
                inside = False
    return ignores


def ignored(path, patterns):
    for p in patterns:
        p = p.rstrip("/")
        if path == p or path.startswith(p + "/") or fnmatch.fnmatch(path, p) \
                or fnmatch.fnmatch(os.path.basename(path), p):
            return True
    return False


def changed_files(repo, base, head="HEAD"):
    return git_lines(repo, "diff", "--name-only", "%s..%s" % (base, head))


def commit_files(repo, sha):
    return git_lines(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", sha)


def diff_text(repo, base, head, paths):
    return git(repo, "diff", "-U0", "--no-color", "%s..%s" % (base, head), "--", *paths) or ""


def defaults_keys(patch, sign):
    keys = []
    for line in patch.splitlines():
        if line.startswith(sign) and not line.startswith(sign * 3):
            m = DEFAULT_KEY.match(line[1:])
            if m:
                keys.append(m.group(1))
    return keys


def major_in_subject(subject):
    for m in MAJOR_WORDS.finditer(subject):
        if not MAJOR_NEGATED.search(subject[:m.start()]):
            return True
    return False


def classify_commit(repo, sha, subject, body, ignores):
    files = commit_files(repo, sha)
    player = [f for f in files if not ignored(f, ignores)]
    if not player:
        return "none", "touches only paths .pkgmeta ignores", files
    text = ID_PREFIX.sub("", subject)
    if major_in_subject(subject) or MAJOR_FOOTER.search(body or ""):
        return "major", "names a breaking change", files
    defaults = [f for f in player if f.startswith("defaults/") and f.endswith(".lua")]
    if defaults:
        patch = git(repo, "show", "-U0", "--no-color", "--format=", sha, "--", *defaults) or ""
        added = set(defaults_keys(patch, "+")) - set(defaults_keys(patch, "-"))
        if added:
            return "minor", "adds default key(s) %s" % ", ".join(sorted(added)[:6]), files
    if PATCH_WORDS.search(text) and not re.search(r"\b(?:add|adds|added|new)\b", text, re.I):
        return "patch", "reads as a fix, re-vendor or wording change", files
    if MINOR_WORDS.search(text):
        return "minor", "reads as something new a player can use", files
    return "patch", "player files changed, nothing new named", files


def proposal_section(repo, tag, base_version, ignores):
    if not tag:
        return {"level": None, "version": None,
                "note": "no release tag: the first version is the owner's (releasing-§2 terms)"}
    fmt = "%H%x1f%s%x1f%b%x1e"
    out = git(repo, "log", "--no-merges", "--format=" + fmt, "%s..HEAD" % tag["name"]) or ""
    commits, rank = [], {"none": 0, "patch": 1, "minor": 2, "major": 3}
    level = "none"
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec.strip():
            continue
        sha, subject, body = (rec.split("\x1f") + ["", ""])[:3]
        lv, why, _ = classify_commit(repo, sha, subject, body, ignores)
        commits.append({"sha": sha[:10], "subject": subject, "level": lv, "why": why})
        if rank[lv] > rank[level]:
            level = lv
    # Possible breaking changes the commit words may not name: default keys removed over the range.
    flags = []
    patch = diff_text(repo, tag["name"], "HEAD", ["defaults"])
    removed = set(defaults_keys(patch, "-")) - set(defaults_keys(patch, "+"))
    if removed:
        flags.append("default key(s) removed since the tag with no re-add: %s; major unless a "
                     "migration step carries the player's value" % ", ".join(sorted(removed)[:10]))
    return {
        "base": base_version,
        "level": None if level == "none" else level,
        "version": bump(base_version, level) if level != "none" else None,
        "set_by": [c for c in commits if c["level"] == level and level != "none"],
        "commits": commits,
        "flags": flags,
        "note": "a heuristic over commit words and defaults diffs; the command reads the diffs and "
                "may raise or lower it with a reason (releasing-§3)",
    }


def hot_path_section(repo, tag):
    stamps = sorted(d for d in (git_lines(repo, "ls-tree", "--name-only", "HEAD", PERF_DIR + "/"))
                    if re.fullmatch(r"\d{8}-\d{6}", os.path.basename(d)))
    bundle = None
    if stamps:
        path = stamps[-1]
        commit = (git(repo, "log", "-1", "--format=%H", "--", path) or "").strip()
        bundle = {"path": path, "commit": commit,
                  "date": (git(repo, "log", "-1", "--format=%cs", commit) or "").strip()}
    base = None
    if tag and bundle and bundle["commit"]:
        later = is_ancestor(repo, tag["commit"], bundle["commit"])
        base = {"kind": "perf bundle", "ref": bundle["commit"]} if later else \
            {"kind": "tag", "ref": tag["name"]}
    elif tag:
        base = {"kind": "tag", "ref": tag["name"]}
    elif bundle and bundle["commit"]:
        base = {"kind": "perf bundle", "ref": bundle["commit"]}
    out = {"newest_bundle": bundle, "base": base, "files": []}
    if not base:
        out["note"] = "no release tag and no perf bundle: nothing to measure from"
        return out
    for path in changed_files(repo, base["ref"]):
        if not path.endswith(".lua") or path.startswith(("tests/", "tools/")):
            continue
        patch = diff_text(repo, base["ref"], "HEAD", [path])
        body = "\n".join(l for l in patch.splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---"))
        head = show(repo, "HEAD", path) or ""
        out["files"].append({
            "path": path,
            "vendored": path.startswith("libs/"),
            "debug_named": bool(DEBUG_NAMED.search(os.path.basename(path))),
            "markers_in_diff": [n for n, rx in HOT_MARKERS if rx.search(body)],
            "markers_in_file": [n for n, rx in HOT_MARKERS if rx.search(head)],
        })
    out["note"] = ("files changed since base, vendored libraries (libs/, shipped in the package) "
                   "flagged vendored, files named for a debug or diagnostic mode flagged "
                   "debug_named; whether a change touches a hot path is judged from the diff, and a "
                   "handler that runs only while a debug or diagnostic mode is on is not one "
                   "(releasing-§2.B11)")
    return out


def schema_literal(repo, ref):
    hits = git_lines(repo, "grep", "-n", "-E", r"NS\.SCHEMA_VERSION\s*=", ref, "--", "*.lua",
                     ":!libs", ":!tests")
    for h in hits:
        # <ref>:<path>:<line>:<text>
        parts = h.split(":", 3)
        if len(parts) == 4:
            m = SCHEMA_LITERAL.search(parts[3])
            if m:
                value = m.group(1).strip()
                out = {"value": value, "at": "%s:%s" % (parts[1], parts[2]), "file": parts[1]}
                if not value.isdigit():
                    # Derived from the steps table (`SCHEMA_STEPS[#SCHEMA_STEPS].to`): the highest
                    # `{ to = N` step in the same file stands in for the literal.
                    tos = [int(x) for x in STEP_TO.findall(show(repo, ref, parts[1]) or "")]
                    out["steps_max"] = max(tos) if tos else None
                return out
    return None


def schema_section(repo, tag):
    if not tag:
        return {"changed": None, "note": "no release tag: B10 does not apply"}
    head, old = schema_literal(repo, "HEAD"), schema_literal(repo, tag["name"])
    literal_file = head["file"] if head else None
    files = [f for f in changed_files(repo, tag["name"])
             if f.endswith(".lua") and not f.startswith(("libs/", "tests/"))
             and (re.search(r"migrat", f, re.I) or re.search(r"(^|/)Database\w*\.lua$", f)
                  or f == literal_file)]
    evidence = []
    if head and old and head["value"] != old["value"]:
        evidence.append("NS.SCHEMA_VERSION %s at %s -> %s at HEAD (%s)"
                        % (old["value"], tag["name"], head["value"], head["at"]))
    elif head and old and head.get("steps_max") is not None and old.get("steps_max") is not None \
            and head["steps_max"] != old["steps_max"]:
        evidence.append("NS.SCHEMA_VERSION's highest step (to = N) %s at %s -> %s at HEAD (%s)"
                        % (old["steps_max"], tag["name"], head["steps_max"], head["at"]))
    for f in files:
        for line in diff_text(repo, tag["name"], "HEAD", [f]).splitlines():
            if line.startswith("+") and not line.startswith("+++") and MIGRATION_STEP.search(line):
                evidence.append("%s: %s" % (f, line[1:].strip()[:160]))
    changed = True if evidence else (None if files else False)
    return {"changed": changed, "head": head, "at_tag": old, "files_changed": files,
            "evidence": evidence,
            "note": "changed=null means migration or database files changed with no clear step; "
                    "the command reads the diff (releasing-§2.B10)"}


def screenshots_section(repo, tag, ignores):
    last = (git(repo, "log", "-1", "--format=%cs", "--", "media/screenshots") or "").strip() or None
    if not tag:
        return {"last_commit_date": last, "visual_candidates": []}
    since = [l.split("\x1f") for l in git_lines(repo, "log", "--no-merges", "--format=%H\x1f%cs\x1f%s",
                                                "%s..HEAD" % tag["name"])]
    cands = []
    for sha, date, subject in since:
        files = [f for f in commit_files(repo, sha) if not ignored(f, ignores)
                 and not f.startswith("media/screenshots")]
        if files and (last is None or date > last):
            cands.append({"sha": sha[:10], "date": date, "subject": subject})
    return {"last_commit_date": last, "visual_candidates": cands,
            "note": "player-file commits newer than the newest screenshot commit; which change "
                    "what a player sees is judged by the command (releasing-§2.W3)"}


def pkgmeta_section(repo, tag, ignores):
    out = {"ignore": ignores}
    if not tag:
        return out
    files = changed_files(repo, tag["name"])
    out["player_files_changed"] = [f for f in files if not ignored(f, ignores)]
    out["nothing_for_players"] = bool(ignores) and not out["player_files_changed"]
    return out


def curseforge_section(repo, tocs):
    """releasing-§2.B14's applicability: an addon is published on CurseForge when a TOC at HEAD
    carries the `## X-Curse-Project-ID:` field (toc-file-§1: published means the project exists,
    and the field goes in when it is created). With no field in any TOC, B14 is n/a; the comment
    standing where the field would go (`# X-Curse-Project-ID: ...`) is reported as the reason."""
    ids, comments = {}, {}
    for toc in tocs:
        text = show(repo, "HEAD", toc) or ""
        value = toc_field(text, "X-Curse-Project-ID")
        ids[toc] = value or None
        m = re.search(r"^#(?!#)\s*X-Curse-Project-ID:\s*(.*?)\s*$", text, re.M)
        comments[toc] = m.group(1) if m else None
    return {"project_ids": ids, "comments": comments, "published": any(ids.values()),
            "note": "published = a TOC carries ## X-Curse-Project-ID (toc-file-§1); not published: "
                    "releasing-§2.B14 is n/a, citing the TOC's comment"}


def roster_row(repo, folder, roster_path):
    path = roster_path or roster_clients.default_roster(repo)
    if not path or not os.path.isfile(path):
        return {"error": "no roster found"}, None
    with open(path, encoding="utf-8") as f:
        text = f.read()
    status, clients = roster_clients.lookup(text, folder)
    slug = None
    for line in text.splitlines():
        if ("`../../%s/`" % folder) in line:
            m = re.search(r"https://github\.com/([\w.-]+/[\w.-]+)", line)
            slug = m.group(1) if m else None
            break
    row = {"roster": path, "clients": clients if status == "ok" else None, "slug": slug}
    if status != "ok":
        row["error"] = "addon %s: %s in the roster" % (folder, status)
    return row, row.get("clients")


def collect(repo, roster=None, libka0s_remote=LIBKA0S_REMOTE, standard_version=None,
            standard_url=STANDARD_URL, network=True):
    tocs = toc_files(repo)
    folder = os.path.basename(os.path.realpath(repo))
    roster_info, clients = roster_row(repo, folder, roster)
    tag = last_tag(repo)
    ignores = pkgmeta_ignores(show(repo, "HEAD", ".pkgmeta"))
    version = version_section(repo, tocs, tag)
    base_version = version["at_tag"] or (tag["version"] if tag else None)
    return {
        "repo": os.path.realpath(repo),
        "addon": folder,
        "head": (git(repo, "rev-parse", "HEAD") or "").strip(),
        "roster": roster_info,
        "branch": branch_state(repo),
        "tag": tag,
        "commits_since_tag": len(git_lines(repo, "rev-list", "--no-merges", "%s..HEAD" % tag["name"]))
        if tag else None,
        "smoke": smoke_section(repo, tag),
        "libka0s": libka0s_section(repo, libka0s_remote, network),
        "standard": standard_section(repo, tocs, clients, standard_version, standard_url, network),
        "interface": interface_section(repo, tocs),
        "version": version,
        "proposal": proposal_section(repo, tag, base_version, ignores),
        "hot_paths": hot_path_section(repo, tag),
        "schema": schema_section(repo, tag),
        "screenshots": screenshots_section(repo, tag, ignores),
        "pkgmeta": pkgmeta_section(repo, tag, ignores),
        "curseforge": curseforge_section(repo, tocs),
        "audit": audit_section(repo),
        "attempt": attempt_section(repo),
    }


# ------------------------------------------------------------- the release state (subcommands)
#
# The exact questions the orchestrators ask (docs/superpowers/specs/2026-12-28-wow-orchestrators-design.md,
# 6.4, 7.1, 7.4, 9.2 and 4.10): is it ready, does a finished step still hold, where does an unfinished
# release stand. All of them read git; only `questions`, `waive`, `set-version` and `set-interface` write,
# and they write one file, the attempt file. Nothing here commits, tags or pushes.

ATTEMPT = RECORD_DIR + "attempt.json"
CF_JSON = "docs/curseforge.json"
BLOCKERS = ["B%d" % n for n in range(1, 19)]     # releasing-§2: every one needs a state in the record
OWED_BEFORE_BUMP = ("B12", "B14")                # read what the bump writes
WAIVABLE = ("B11",)                              # releasing-§2, *Waivers*; B17 only one deviation at a time
NO_WORK = ("no", "not now", "never", "leave")    # answers that ask for nothing to be done
KINDS = ("code", "library-feature", "seed", "docs", "readme", "sim", "debug", "settings", "interface", "other")
STEPS = ("libka0s", "standard", "interface", "audit", "fixes", "settings", "seeds", "debug", "sim", "docs",
         "readme", "version", "tests", "checklist")
ROOT_DOCS = ("README.md", "CLAUDE.md", "DEPENDENCIES.md")
SIM_PATHS = ["core", "modules", "settings", "defaults", "locales", ":(glob)*.toc"]
# Lua the debug check does not read: vendored code (its console and the lines it writes excepted), the
# suites, the tools and the word tables.
NOT_TRACED = re.compile(r"^(?:tests|tools|docs|locales)/|^libs/(?!LibKa0s/(?:DebugLog|Slash|Launcher|Lifecycle|Options)"
                        r"[A-Za-z]*\.lua$)", re.I)
# Lua the settings review does not read. The words a player reads and the library's composed rows count.
NOT_A_SETTING = re.compile(r"^(?:tests|tools|docs)/|^libs/(?!LibKa0s/Options[A-Za-z]*\.lua$)", re.I)
# The dated or generated records under docs/. What is written there is never documentation drift.
RECORD_STORES = re.compile(r"^docs/(?:audits|automated-tests|debug-coverage|perf-analysis|pre-release-checklist|revendor|"
                           r"reviews|seed-research|settings|settings-coverage|settings-review|"
                           r"settings-rework|superpowers|test-sim)/")
DATED_DIR = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:-(\d+))?$")
RUN_DIR = re.compile(r"^\d{8}-\d{6}$")
RELEASE_SUBJECT = re.compile(r"^Release (\d+\.\d+\.\d+)$")
STANDARD_LINE = re.compile(r"^[\s>|*_-]*(?:Ka0s WoW Addon )?Standard\b.{0,80}?\bv(\d+\.\d+\.\d+)", re.I)
STANDARD_ANY = re.compile(r"\bstandard\b.{0,80}?\bv(\d+\.\d+\.\d+)", re.I)
DEVIATION_ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-\d+[a-z]?\b")


class Unreadable(Exception):
    """A file or an argument this helper cannot use. The message is for the caller."""


def today():
    return datetime.date.today().isoformat()


def rev(repo, ref):
    return (git(repo, "rev-parse", "--verify", "-q", ref + "^{commit}") or "").strip() or None


def short(sha):
    return (sha or "")[:10]


def blob(repo, ref, path):
    """The file's bytes at ref, or None. Bytes, so a binary file compares and never fails to decode."""
    try:
        r = subprocess.run(["git", "-C", repo, "show", "%s:%s" % (ref, path)], capture_output=True,
                           timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def tree_diff(repo, a, b="HEAD"):
    """Every path whose content differs between two commits, both ends of a rename included. The
    trees are compared, not the commit lists, so a merge or a record's own commit changes nothing.
    None when either commit is not here."""
    out = git(repo, "diff", "--name-only", "--no-renames", "-z", a, b) if a and b else None
    return None if out is None else [p for p in out.split("\0") if p]


def is_doc(path):
    return path.startswith("docs/") or path in ROOT_DOCS


def dirty_paths(repo):
    out = git(repo, "status", "--porcelain", "--no-renames", "-z")
    return [e[3:] for e in (out or "").split("\0") if e]


def commits_since(repo, base):
    """[{sha, chain, subject, files}] for base..HEAD. A merge lists only what it changed itself."""
    out = git(repo, "log", "-c", "--name-only", "--no-renames",
              "--format=%x1e%H%x1f%(trailers:key=Wow-Chain,valueonly,separator=%x2C)%x1f%s%x1f",
              "%s..HEAD" % base)
    rows = []
    for rec in (out or "").split("\x1e")[1:]:
        sha, chain, subject, files = (rec.split("\x1f") + ["", "", ""])[:4]
        rows.append({"sha": sha, "chain": chain.strip(), "subject": subject,
                     "files": [f for f in files.splitlines() if f.strip()]})
    return rows


def dated_bundles(repo, store, ref="HEAD"):
    """The dated folders under store at ref, oldest first; `-2` sorts after the plain date."""
    names = [os.path.basename(p) for p in git_lines(repo, "ls-tree", "-d", "--name-only", ref, store)]
    hits = [(m.group(1), int(m.group(2) or 1), n) for n in names for m in [DATED_DIR.match(n)] if m]
    return [store + n for _, _, n in sorted(hits)]


def last_commit(repo, path):
    return (git(repo, "log", "-1", "--format=%H", "--", path) or "").strip() or None


def toc_version(repo, ref="HEAD"):
    for t in toc_files(repo):
        v = toc_field(show(repo, ref, t), "Version")
        if v:
            return v
    return None


# ---- the attempt file

def new_attempt(after):
    return {"after": after, "questions": [], "version": None, "waivers": [], "interface": None}


def eol_of(repo, path):
    out = git(repo, "check-attr", "eol", "--", path) or ""
    if out.strip().endswith(": crlf"):
        return "\r\n"
    if out.strip().endswith(": lf"):
        return "\n"
    return "\r\n" if (git(repo, "config", "core.autocrlf") or "").strip() == "true" else "\n"


def parse_attempt(text, where):
    try:
        data = json.loads(text)
    except ValueError as e:
        raise Unreadable("%s is not valid JSON: %s" % (where, e))
    if not isinstance(data, dict):
        raise Unreadable("%s does not hold an object" % where)
    out = new_attempt(None)
    out.update(data)
    return out


def load_attempt(repo, released=False):
    """The attempt file of the release now being prepared, from the working tree. It ends with the
    release: once a release tag carries this same attempt (the same `after`), a new one starts. With
    released=True it is returned even so, for the moment between creating a tag and pushing it."""
    path = os.path.join(repo, ATTEMPT)
    tag = last_tag(repo)
    if not os.path.isfile(path):
        return new_attempt(tag["name"] if tag else None)
    with open(path, encoding="utf-8") as f:
        data = parse_attempt(f.read(), ATTEMPT)
    if released:
        return data
    for name in git_lines(repo, "tag", "--list", "*-release"):
        if not RELEASE_TAG.match(name):
            continue
        text = show(repo, name, ATTEMPT)
        if text is not None and parse_attempt(text, "%s:%s" % (name, ATTEMPT))["after"] == data["after"]:
            return new_attempt(name)
    return data


def save_attempt(repo, data):
    path = os.path.join(repo, ATTEMPT)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clean = dict(data, questions=[{k: v for k, v in q.items() if k not in ("open", "waiting")}
                                  for q in data["questions"]])
    with open(path, "w", encoding="utf-8", newline=eol_of(repo, ATTEMPT)) as f:
        json.dump(clean, f, indent=2, ensure_ascii=False)
        f.write("\n")


def asks_for_work(answer):
    return bool(answer) and answer.strip().rstrip(".").lower() not in NO_WORK


def waiting(q):
    """An answer that asks for work which is not done yet."""
    return asks_for_work(q.get("answer")) and not q.get("applied")


def to_record(q):
    """A refusal its step still has to write down: a declined library feature in the re-vendor bundle, a
    rejected seed in the contract. `leave` rules nothing, so there is nothing to write."""
    answer = (q.get("answer") or "").strip().rstrip(".").lower()
    return q.get("kind") in ("library-feature", "seed") and answer in NO_WORK and answer != "leave" \
        and not q.get("applied")


def waived(q, waivers):
    return q["id"] in {w.get("id") for w in waivers}


def is_open(q, waivers=()):
    """Open until answered; an answer that asks for work, until the work is done. A question that
    blocks the release closes only by the work or by a waiver: `no` or `leave` does not close it."""
    if waived(q, waivers):
        return False
    if q.get("applied"):
        return False
    return not q.get("answer") or waiting(q) or bool(q.get("blocks_release"))


def add_questions(attempt, step, items):
    """Merge a step's questions by id. An answer is kept, with two exceptions that ask again: `leave`
    when the evidence changed, and accepted work already carried out (the finding is still there). A
    refusal its step has written down stays a refusal."""
    def evidence(q):
        # A line number moves with every edit above it; that is not new evidence.
        return re.sub(r":\d+(?:-\d+)?\b", "", str(q.get("evidence") or "")).strip()

    by_id = {q["id"]: q for q in attempt["questions"]}
    for item in items:
        if not isinstance(item, dict) or not str(item.get("id") or "").strip() or not item.get("question"):
            raise Unreadable("each question needs an id and a question: %s" % json.dumps(item)[:200])
        kind = item.get("kind", "other")
        if kind not in KINDS:
            raise Unreadable("%s: kind %r is not one of %s" % (item["id"], kind, ", ".join(KINDS)))
        q = {"id": str(item["id"]).strip(), "asked_by": step,
             "apply_in": "fixes" if kind == "code" else step, "kind": kind}
        for key in ("question", "evidence", "before", "after", "recommendation"):
            if item.get(key) is not None:
                q[key] = item[key]
        q["changes_files"] = bool(item.get("changes_files", True))
        q["blocks_release"] = bool(item.get("blocks_release", False))
        q.update(answer=None, date=None, applied=False)
        old = by_id.get(q["id"])
        if old and old.get("answer") and not (old.get("applied") and asks_for_work(old["answer"])):
            left = old["answer"].strip().rstrip(".").lower() == "leave"
            if not left or evidence(old) == evidence(q):
                q.update(answer=old["answer"], date=old.get("date"), applied=bool(old.get("applied")))
        if old:
            old.clear()
            old.update(q)
        else:
            attempt["questions"].append(q)
            by_id[q["id"]] = q


def find_question(attempt, qid):
    for q in attempt["questions"]:
        if q["id"] == qid:
            return q
    raise Unreadable("no question %s in %s: nothing was changed" % (qid, ATTEMPT))


# ---- the record, the battery and the version

def newest_record(repo, ref="HEAD"):
    """(folder, result.json as an object, None) for the newest record at ref, or (folder, None, why)."""
    folders = dated_bundles(repo, RECORD_DIR, ref)
    if not folders:
        return None, None, "there is no release checklist record under %s" % RECORD_DIR
    text = show(repo, ref, folders[-1] + "/result.json")
    if text is None:
        return folders[-1], None, "the newest record, %s, has no result.json" % folders[-1]
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except ValueError as e:
        return folders[-1], None, "%s/result.json cannot be read: %s" % (folders[-1], e)
    return folders[-1], data, None


def record_version(result):
    return ((result or {}).get("version") or {}).get("value")


def blocking_states(result, attempt, after_bump):
    """[(id, state)] of the blockers a record does not clear."""
    states = result.get("states") or {}
    waivers = {w.get("id") for w in attempt["waivers"]}
    ids = BLOCKERS + sorted(k for k in states if re.match(r"^B\d+$", k) and k not in BLOCKERS)
    return [(bid, states.get(bid) or "missing") for bid in ids
            if states.get(bid) not in ("pass", "n/a")
            and not (bid in waivers and bid in WAIVABLE)
            and not (states.get(bid) == "owed" and not after_bump and bid in OWED_BEFORE_BUMP)]


def record_problems(result, attempt, after_bump, version):
    """Why a record does not clear the release: the states are read, not only the verdict."""
    out = []
    want = "after-bump" if after_bump else "check"
    if result.get("moment") != want:
        out.append("the newest record's moment is %s, not %s" % (result.get("moment"), want))
    if result.get("verdict") != "ready":
        out.append("the newest record's verdict is %s" % result.get("verdict"))
    if version and record_version(result) != version:
        out.append("the newest record is for version %s, not %s" % (record_version(result), version))
    out += ["releasing-§2.%s is %s in the newest record" % row
            for row in blocking_states(result, attempt, after_bump)]
    return out


def closed_deviation_problems(repo, result):
    """B17: a commit that names a deviation does not close it. The rule must have been read as met
    at a line that is there."""
    out = []
    audits = dated_bundles(repo, "docs/audits/")
    since = last_commit(repo, audits[-1]) if audits else None
    head = result.get("evaluated_head")
    for row in result.get("closed_deviations") or []:
        did = row.get("id")
        sha = rev(repo, str(row.get("commit") or "-"))
        subject = git(repo, "log", "-1", "--format=%s", sha) if sha else ""
        if did not in prefix_ids(subject or ""):
            out.append("deviation %s: its closing commit %s does not start with that id"
                       % (did, row.get("commit")))
        elif not is_ancestor(repo, sha, "HEAD") or (since and is_ancestor(repo, sha, since)):
            out.append("deviation %s: %s is not a commit made after the newest audit" % (did, short(sha)))
        m = re.match(r"^(.+?):(\d+)", str(row.get("read_at") or ""))
        text = show(repo, head, m.group(1)) if m and head else None
        if text is None or not 1 <= int(m.group(2)) <= len(text.splitlines()):
            out.append("deviation %s: a commit names it, but no line was read to see the rule met" % did)
    return out


def version_swapped(old_text, new_text, old, new):
    """True when new_text is old_text with the version number old replaced by new, and nothing else."""
    if old_text == new_text:
        return True
    if not (old_text and new_text and old and new):
        return False
    try:
        a, b = old_text.decode("utf-8").split("\n"), new_text.decode("utf-8").split("\n")
    except UnicodeDecodeError:
        return False
    number = re.compile(r"(?<![\d.])%s(?!\d|\.\d)" % re.escape(old))
    return len(a) == len(b) and all(x == y or number.sub(new, x) == y for x, y in zip(a, b))


def beyond_a_bump(repo, base, head, old, new):
    """The paths that differ between two commits by more than a version bump explains: anything that
    is not a document, unless swapping the version number explains it. libs/ and the kit are never a
    bump's. None when a commit is missing."""
    paths = tree_diff(repo, base, head)
    if paths is None:
        return None
    return [p for p in paths if not is_doc(p) and (
        p.startswith(("libs/", "tests/_kit/"))
        or not version_swapped(blob(repo, base, p), blob(repo, head, p), old, new))]


def battery_problem(repo, version):
    """None when the newest release battery passes, is for this version and still covers HEAD; else why
    not. version=None takes the battery's own number, which must be newer than the last release. Once the
    TOC carries that version, the bump's own edits are explained; `ready`, `holds` and both moments ask
    this one question, or a bumped and never tagged version could be neither re-tested nor cleared."""
    store = "docs/automated-tests/"
    runs = sorted(os.path.basename(p) for p in git_lines(repo, "ls-tree", "-d", "--name-only", "HEAD", store)
                  if RUN_DIR.match(os.path.basename(p)))
    m = run = None
    for name in reversed(runs):
        try:
            data = json.loads(show(repo, "HEAD", "%s%s/manifest.json" % (store, name)) or "")
        except ValueError:
            continue
        if data.get("release") and (version is None or data["release"] == version):
            m, run = data, store + name
            break
    if m is None:
        return "there is no release battery%s under %s" % (" for %s" % version if version else "", store)
    if version is None:
        tag = last_tag(repo)
        if tag and (vkey(m["release"]) or (0,)) <= vkey(tag["version"]):
            return "the newest release battery, %s, is for %s, which is already released" % (run, m["release"])
        version = m["release"]
    sha = rev(repo, str((m.get("git") or {}).get("sha") or "-"))
    if not sha:
        return "%s ran on a commit that is not in this repo" % run
    if (m.get("git") or {}).get("dirty"):
        return "%s ran on a dirty tree" % run
    bad = manifest_failures(m, blob(repo, sha, "tests/perf.lua") is None)
    if bad:
        return "%s does not pass: %s" % (run, "; ".join(bad))
    bumped = toc_version(repo) == version
    changed = beyond_a_bump(repo, sha, "HEAD", toc_version(repo, sha) if bumped else None,
                            version if bumped else None)
    if changed is None:
        return "%s cannot be compared with HEAD" % run
    if changed:
        return "%s no longer covers the tree; changed since: %s" % (run, listed(changed))
    return None


def manifest_failures(m, no_perf_file):
    """The release gate of automated-tests-§3, read from the manifest. A suite that did not run is
    not a pass, except perf where there is nothing to run."""
    suites = m.get("suites") or {}
    out = []
    for name in ("lint", "tests", "perf", "complexity"):
        status = (suites.get(name) or {}).get("status")
        if status != "pass" and not (name == "perf" and status == "skip" and no_perf_file):
            out.append("%s is %s" % (name, status or "missing"))
    if (suites.get("tests") or {}).get("failed") != 0:
        out.append("tests.failed is %s" % (suites.get("tests") or {}).get("failed"))
    cx = suites.get("complexity") or {}
    for key in ("warnings", "blindFiles"):
        if cx.get(key) != 0:
            out.append("complexity.%s is %s" % (key, cx.get(key)))
    if cx.get("crashedFiles", 0) != 0:
        out.append("complexity.crashedFiles is %s" % cx["crashedFiles"])
    return out


def listed(paths, limit=8):
    return ", ".join(paths[:limit]) + (" and %d more" % (len(paths) - limit) if len(paths) > limit else "")


# ---- origin

def origin_refs(repo, network, *refs):
    """{ref: sha} as origin has them now, or None when origin cannot be read."""
    if not network:
        return None
    out = git(repo, "ls-remote", "origin", *refs)
    if out is None:
        return None
    return {l.split("\t")[1]: l.split("\t")[0] for l in out.splitlines() if "\t" in l}


def origin_default(repo, network):
    """(default branch, origin's sha for it, or None)."""
    default = branch_state(repo)["default"]
    refs = origin_refs(repo, network, "refs/heads/" + default)
    if refs is None and not network:
        return default, rev(repo, "refs/remotes/origin/" + default)
    return default, (refs or {}).get("refs/heads/" + default)


def open_bugs(repo, roster):
    """(open critical and high bugs, None), or (None, why they could not be read)."""
    info, _ = roster_row(repo, os.path.basename(os.path.realpath(repo)), roster)
    if not info.get("slug"):
        return None, info.get("error") or "the roster names no repository"
    found = []
    for sev in ("critical", "high"):
        cmd = ["gh", "issue", "list", "--repo", info["slug"], "--state", "open", "--label", "bug",
               "--label", "severity:" + sev, "--json", "number,title"]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if r.returncode != 0:
                return None, r.stderr.strip()[:200] or "gh failed"
            found += ["#%s %s" % (i["number"], i["title"]) for i in json.loads(r.stdout)]
        except (OSError, subprocess.SubprocessError, ValueError, KeyError) as e:
            return None, str(e)
    return found, None


def current_standard(a):
    """The standard's current version, or raise Unreadable."""
    if a.standard_version:
        return a.standard_version
    if a.no_network:
        raise Unreadable("the current standard version was not read (--no-network)")
    try:
        return fetch_standard_version(a.standard_url)
    except Exception as e:  # noqa: BLE001  (any fetch failure means "not known", never "current")
        raise Unreadable("the current standard version cannot be read: %s" % e)


# ---- ready

def ready_reasons(repo, a):
    out = []
    after = a.after_bump
    folder, result, why = newest_record(repo)
    dirty = dirty_paths(repo)
    if any(p.startswith(RECORD_DIR) for p in dirty):
        out.append("the release checklist record or the attempt file is not committed")
    if dirty:
        out.append("the tree is not clean: %s" % listed(dirty))
    if result is None:
        return out + [why]
    version = a.version or record_version(result)
    # Between creating a tag and pushing it, the attempt it ends is still the one that counts.
    at_tag = after and version and rev(repo, "refs/tags/%s-release" % version) == rev(repo, "HEAD")
    attempt = load_attempt(repo, released=at_tag)
    out += record_problems(result, attempt, after, version)
    out += closed_deviation_problems(repo, result)
    changed = tree_diff(repo, rev(repo, str(result.get("evaluated_head") or "-")))
    if changed is None:
        out.append("the commit the record evaluated, %s, is not here" % result.get("evaluated_head"))
    else:
        changed = [p for p in changed if not p.startswith(RECORD_DIR)]
        if changed:
            out.append("changed since the record was made: %s" % listed(changed))
    chosen = attempt["version"] or {}
    if not after and chosen.get("chosen") and version != chosen["chosen"]:
        out.append("the owner chose version %s, not %s" % (chosen["chosen"], version))
    if chosen.get("notes") and chosen["notes"] != (result.get("version") or {}).get("notes"):
        out.append("the owner's release notes are not the ones in the record")
    if version:
        problem = battery_problem(repo, version)
        if problem:
            out.append(problem)
    else:
        out.append("the record names no version")
    for q in attempt["questions"]:
        if (q.get("changes_files") or q.get("blocks_release")) and is_open(q, attempt["waivers"]):
            state = "its accepted work is not done" if waiting(q) else \
                "answered %r, but it blocks the release" % q["answer"] if q.get("answer") else "not answered"
            out.append("question %s is open (%s): %s" % (q["id"], state, q.get("question")))
    return out + (after_bump_reasons(repo, a, version) if after else fresh_reasons(repo, a, result))


def fresh_reasons(repo, a, result):
    """What may have moved outside the repo since the record: read again now (design 9.2, point 4)."""
    out = []
    default, remote = origin_default(repo, not a.no_network)
    if not remote:
        out.append("origin's %s cannot be read" % default)
    elif not is_ancestor(repo, remote, "HEAD"):
        out.append("origin's %s has commits this branch lacks (%s): nobody checked the merge of the two"
                   % (default, short(remote)))
    lib = libka0s_section(repo, a.libka0s_remote, not a.no_network)
    if not lib["newest"]:
        out.append("the newest LibKa0s tag cannot be read: %s" % lib.get("newest_error"))
    elif lib["newest"] != str(result.get("libka0s") or "").lstrip("v") or not lib["current"]:
        out.append("LibKa0s v%s is out; the record has %s and the addon carries v%s"
                   % (lib["newest"], result.get("libka0s"), lib["vendored"]))
    try:
        std = current_standard(a)
        if std != str(result.get("standard_version") or "").lstrip("v"):
            out.append("the standard is at v%s; the record was made against %s"
                       % (std, result.get("standard_version")))
    except Unreadable as e:
        out.append(str(e))
    bugs, why = (None, "not read (--no-network)") if a.no_network else open_bugs(repo, a.roster)
    if bugs is None:
        out.append("open critical and high bugs cannot be read: %s" % why)
    elif bugs:
        out.append("open critical or high bugs: %s" % listed(bugs))
    return out


def after_bump_reasons(repo, a, version):
    out = []
    if version and toc_version(repo) != version:
        out.append("the TOC says %s, not %s" % (toc_version(repo), version))
    default, remote = origin_default(repo, not a.no_network)
    here = (git(repo, "branch", "--show-current") or "").strip()
    if here != default:
        out.append("HEAD is on %s, not on the default branch %s" % (here or "no branch", default))
    if not remote:
        out.append("origin's %s cannot be read" % default)
    elif remote != rev(repo, "HEAD"):
        out.append("HEAD is not what origin has on %s" % default)
    return out


# ---- holds

def hold_problem(repo, step, a):
    """None when the step's last result still holds, else the reason it does not (design 6.4)."""
    # First of all, for every step: an answer waiting for it. Without this an accepted library feature
    # would never be built, because the vendored tag is already the newest.
    held = [q["id"] for q in load_attempt(repo)["questions"]
            if q.get("apply_in") == step and (waiting(q) or to_record(q))]
    if held:
        return "the owner's answers are waiting for this step: %s" % ", ".join(held)
    return {
        "libka0s": hold_libka0s, "standard": hold_standard, "interface": hold_interface,
        "audit": hold_audit, "fixes": lambda *_: None, "settings": hold_settings, "debug": hold_debug,
        "sim": hold_sim, "docs": hold_docs, "tests": hold_tests,
        "seeds": lambda *_: "only the contract's own Status can say; run the specialist's status check",
        "readme": lambda *_: "never skipped: it is cheap",
        "version": lambda *_: "never skipped", "checklist": lambda *_: "never skipped",
    }[step](repo, a)


def hold_libka0s(repo, a):
    lib = libka0s_section(repo, a.libka0s_remote, not a.no_network)
    if lib["current"]:
        return None
    return lib.get("error") or lib.get("newest_error") or \
        "the addon carries LibKa0s v%s and v%s is out" % (lib["vendored"], lib["newest"])


def hold_standard(repo, a):
    version = current_standard(a)
    _, clients = roster_row(repo, os.path.basename(os.path.realpath(repo)), a.roster)
    std = standard_section(repo, toc_files(repo), clients, version, a.standard_url, False)
    missing = [k for k, ok in std["places"].items() if not ok]
    if missing:
        return "references to the standard are missing: %s" % ", ".join(missing)
    for q in std["quirks"]:
        if q["expected"] and not q["present"]:
            return "%s is missing" % q["file"]
        if q["present"] and q["expected"] is False:
            return "%s is for a client the addon does not ship" % q["file"]
        if q["present"] and q["stamp"] != version:
            return "%s is stamped v%s and the standard is at v%s" % (q["file"], q["stamp"], version)
    return None if std["stamps_current"] else "no quirks catalog carries the standard's version"


def hold_interface(repo, a):
    saved = load_attempt(repo)["interface"] or {}
    want = {"retail": a.retail or saved.get("retail"), "forever": a.forever or saved.get("forever")}
    _, clients = roster_row(repo, os.path.basename(os.path.realpath(repo)), a.roster)
    need = {"retail+forever": ["retail", "forever"], "forever": ["forever"],
            "retail": ["retail"], "retail-pending": ["retail"]}.get(clients)
    facts = interface_section(repo, toc_files(repo))
    for row in facts["tocs"]:
        if row["clients"] != (need or row["clients"]) or not row["numbers"]:
            return "%s: the Interface line names %s, and the addon ships %s" % (
                row["file"], ", ".join(row["clients"]) or "nothing", clients)
        for number, client in zip(row["numbers"], row["clients"]):
            if not str(want[client] or "").isdigit():
                return "no confirmed %s number to compare with" % client
            if number != int(want[client]):
                return "%s: the %s number is %d, not %s" % (row["file"], client, number, want[client])
    return None if facts["badges_match"] else "the README's Interface badges do not match the TOC"


def bundle_standard(repo, folder):
    """The standard version a bundle names, from its own Standard line; an earlier one it mentions
    in passing ("Prior audit: ... against v2.64.0") does not count."""
    texts = [show(repo, "HEAD", p) or "" for p in
             git_lines(repo, "ls-tree", "--name-only", "HEAD", folder + "/") if p.endswith(".md")]
    for rx in (STANDARD_LINE, STANDARD_ANY):
        for text in texts:
            for line in text.splitlines():
                m = rx.search(line)
                if m and not re.search(r"\b(?:prior|previous|earlier|last)\b", line[:m.end()], re.I):
                    return m.group(1)
    return None


def hold_audit(repo, a):
    bundles = dated_bundles(repo, "docs/audits/")
    if not bundles:
        return "there is no audit yet"
    named, version = bundle_standard(repo, bundles[-1]), current_standard(a)
    if named != version:
        return "%s names standard %s and the standard is at v%s" % (
            bundles[-1], "v" + named if named else "no version", version)
    for c in commits_since(repo, last_commit(repo, bundles[-1])):
        code = [f for f in c["files"] if not is_doc(f) and not f.startswith("media/screenshots/")]
        if code and not c["chain"]:
            return "%s changed code outside a chain since the audit: %s" % (short(c["sha"]), listed(code))
    return None


def hold_sim(repo, a):
    bundles = dated_bundles(repo, "docs/test-sim/")
    if not bundles:
        return "there is no test and sim data bundle yet"
    since = "%s..HEAD" % last_commit(repo, bundles[-1])
    touched = git_lines(repo, "log", "-1", "--format=%h %s", since, "--", *SIM_PATHS)
    if touched:
        return "changed since %s: %s" % (bundles[-1], touched[0])
    return section_problem(repo, a, bundles[-1], "preview-mode")


# A Lua comment, or a string that must not be read as holding one.
LUA_COMMENT = re.compile(r"""--\[(=*)\[.*?\]\1\]|--[^\n]*|\[(=*)\[.*?\]\2\]"""
                         r"""|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""", re.S)


def lua_code(text):
    """The file's lines without its comments and without the lines that held nothing else."""
    bare = LUA_COMMENT.sub(lambda m: " " if m.group(0).startswith("--") else m.group(0), text or "")
    return [l.rstrip() for l in bare.splitlines() if l.strip()]


def hold_debug(repo, a):
    bundles = dated_bundles(repo, "docs/debug-coverage/")
    if not bundles:
        return "there is no debug coverage bundle yet"
    # The sim step after this one adds sample data only.
    return code_problem(repo, bundles[-1], bundles[-1], NOT_TRACED, ("/sim",)) or \
        section_problem(repo, a, bundles[-1], "debug-logging")


def hold_settings(repo, a):
    bundles = dated_bundles(repo, "docs/settings/")
    if not bundles:
        return "there is no settings bundle yet"
    # Measured from the inventory, which is frozen: the ledger beside it moves with every ruled change.
    # What the step built was reviewed when it was proposed, and debug lines and sample data are no settings.
    return code_problem(repo, bundles[-1], bundles[-1].rstrip("/") + "/01_INVENTORY.md", NOT_A_SETTING,
                        ("/settings", "/debug", "/sim")) or \
        section_problem(repo, a, bundles[-1], "options-ui")


def code_problem(repo, bundle, since, unread, own):
    """None while no commit after the last one on `since` changed Lua the bundle's check reads, else why
    the bundle no longer holds. A commit of a chain step in `own` does not count, nor does a corrected
    comment or a bump's version number."""
    for c in commits_since(repo, last_commit(repo, since)):
        if c["chain"].endswith(own):
            continue
        code = [f for f in c["files"] if f.endswith(".lua") and not unread.match(f)
                and lua_code(show(repo, c["sha"] + "^", f)) != lua_code(show(repo, c["sha"], f))]
        if code and RELEASE_SUBJECT.match(c["subject"]):
            before = c["sha"] + "^"
            more = beyond_a_bump(repo, before, c["sha"], toc_version(repo, before), toc_version(repo, c["sha"]))
            code = [f for f in code if more is None or f in more]
        if code:
            return "%s changed code since %s: %s" % (short(c["sha"]), bundle, listed(code))
    return None


def section_problem(repo, a, bundle, section):
    """None while the standard's section still reads as it did in the version the bundle names, else why
    the bundle no longer holds."""
    path = "standards/standards/%s.md" % section
    named, version = bundle_standard(repo, bundle), current_standard(a)
    if not named:
        return "%s names no standard version" % bundle
    if named == version:
        return None
    # Not every version has a tag, so the old text is found through the commit that replaced the version:
    # the one before it holds the final text, whatever was added after the number was first written.
    roster = a.roster or roster_clients.default_roster(repo)
    checkout = a.standard_repo or (os.path.dirname(os.path.dirname(os.path.abspath(roster))) if roster else None)
    if not checkout or not rev(checkout, "HEAD"):
        return "no checkout of the standard to compare %s v%s with" % (section, named)
    default = branch_state(checkout)["default"]
    now = next((r for r in ("refs/remotes/origin/" + default, "HEAD") if rev(checkout, r)), "HEAD")
    title = "Ka0s WoW Addon Standard (v%s"
    if (title % version) not in (show(checkout, now, "standards/STANDARDS.md") or "").split("\n", 1)[0]:
        return "the standard's checkout is not at v%s" % version
    commits = git_lines(checkout, "log", "-1", "--format=%H", "-S", title % (named + ","), now,
                        "--", "standards/STANDARDS.md")
    old = show(checkout, commits[0] + "^", path) if commits else None
    if old is None:
        return "the text of %s at v%s was not found" % (section, named)
    return None if old == show(checkout, now, path) else \
        "the standard's %s section changed since v%s" % (section, named)


def hold_docs(repo, a):
    # The last sync: its commit trailer, or what the last record says, whichever is later.
    base = None
    for line in git_lines(repo, "log", "--format=%H%x1f%(trailers:key=Wow-Chain,valueonly,separator=%x2C)"):
        sha, chain = line.split("\x1f")
        if any(c.strip().endswith("/docs") for c in chain.split(",")):
            base = sha
            break
    _, result, _ = newest_record(repo)
    for step in (result or {}).get("steps") or []:
        sha = rev(repo, str(step.get("head") or "-"))
        if step.get("id") == "docs" and step.get("status") in ("done", "unchanged") and sha \
                and is_ancestor(repo, sha, "HEAD") and (not base or is_ancestor(repo, base, sha)):
            base = sha
    if not base:
        return "no docs sync is on record"
    changed = [p for p in tree_diff(repo, base) or [] if p != "README.md" and not RECORD_STORES.match(p)]
    if SMOKE in changed and results_only(show(repo, base, SMOKE), show(repo, "HEAD", SMOKE))[0]:
        changed.remove(SMOKE)
    return "changed since the last docs sync (%s): %s" % (short(base), listed(changed)) if changed else None


def hold_tests(repo, a):
    version = a.version or (load_attempt(repo)["version"] or {}).get("chosen")
    return battery_problem(repo, version)


# ---- the owner's smoke results

def results_only(old, new):
    """(True, changed ids) when two texts of docs/smoke-tests.md differ only in Result text; else
    (False, the first line that differs otherwise). Same lines, same checks: a line added, removed
    or reworded is not a result."""
    a, b = (old or "").splitlines(), (new or "").splitlines()
    if len(a) != len(b):
        return False, "lines were added or removed"
    cols, checks = [], parse_smoke(new)
    starts = sorted((c["line"], cid) for cid, c in checks.items())
    ids = []
    for n, (x, y) in enumerate(zip(a, b), 1):
        cells = [re.split(r"(?<!\\)\|", t.strip().strip("|")) for t in (x, y)]
        if not y.startswith("|"):
            cols = []
        elif n < len(b) and TABLE_SEPARATOR.match(b[n]) and not TABLE_ROW.match(y):
            cols = [i for i, _ in result_columns([c.strip() for c in cells[1]])]
        if x.rstrip() == y.rstrip():
            continue
        same = False
        if x.startswith("|") and TABLE_ROW.match(x) and len(cells[0]) == len(cells[1]):
            same = all(i in cols or p.strip() == q.strip() for i, (p, q) in enumerate(zip(*cells)))
        elif not x.startswith("|"):
            heads = []
            for t in (x, y):
                hit = next((h for h in RESULT.finditer(t) if not ARTICLE_BEFORE.search(t[:h.start()])), None)
                heads.append(t[:hit.start(2)].rstrip() if hit else None)
            same = heads[0] is not None and heads[0] == heads[1]
        if not same:
            return False, "line %d changed outside its Result: %s" % (n, y.strip()[:120])
        owner = [cid for line, cid in starts if line <= n]
        if owner and owner[-1] not in ids:
            ids.append(owner[-1])
    return True, ids


# ---- state

def release_state(repo, a):
    """(word, reason): where an unfinished release stands (design 7.4), read from git alone."""
    toc = (toc_files(repo) or [None])[0]
    version = toc_version(repo)
    dirty = dirty_paths(repo)
    on_disk = {}
    for name in ([toc] if toc else []) + ["README.md"]:
        try:
            with open(os.path.join(repo, name), encoding="utf-8") as f:
                on_disk[name] = f.read()
        except OSError:
            on_disk[name] = ""
    edited = toc in dirty and toc_field(on_disk.get(toc), "Version") != version
    if not edited and "README.md" in dirty:
        top, _ = history_top(show(repo, "HEAD", "README.md"))
        now, _ = history_top(on_disk["README.md"])
        edited = now != top
    if edited:
        return "bump-uncommitted", "the version is edited and not committed: %s" % listed(dirty)

    tag = last_tag(repo)
    network = not a.no_network
    default, remote = origin_default(repo, network)
    head = rev(repo, "HEAD")
    name = "%s-release" % version
    tagged = rev(repo, "refs/tags/" + name)
    if tagged:
        ref = "refs/tags/" + name
        refs = origin_refs(repo, network, ref)
        if refs is not None and ref in refs:
            return "unbumped", "%s is released, tag %s is on origin" % (version, name)
        if tagged == head:
            return "tag-unpushed", "tag %s is on HEAD and %s" % (
                name, "not on origin" if refs is not None else "origin could not be asked for it")
        return "unbumped", "tag %s exists here and not on origin, and HEAD has moved past it" % name

    span = "%s..HEAD" % tag["name"] if tag else "HEAD"
    bump_sha = None
    for line in git_lines(repo, "log", "--no-merges", "--format=%H%x1f%s", span):
        sha, subject = line.split("\x1f", 1)
        m = RELEASE_SUBJECT.match(subject)
        if m and m.group(1) == version:
            bump_sha = sha
            break
    if not bump_sha:
        if tag and version != tag["version"]:
            return "stale", "the TOC says %s, the last tag is %s, and no `Release %s` commit follows it" % (
                version, tag["name"], version)
        return "unbumped", "no bump since %s" % (tag["name"] if tag else "the first commit")
    problem = bump_problem(repo, bump_sha, version)
    if problem:
        return "stale", problem

    label = "Release %s (%s)" % (version, short(bump_sha))
    if not remote:
        return "publish", "%s is committed, and origin has no %s that can be read" % (label, default)
    if not is_ancestor(repo, bump_sha, remote):
        return "publish", "%s is not on origin's %s" % (label, default)
    pushed = is_ancestor(repo, "HEAD", remote)
    folder, result, _ = newest_record(repo)
    attempt = load_attempt(repo)
    why = record_problems(result, attempt, True, version) if result else ["no record"]
    if result and why and result.get("moment") == "after-bump" and record_version(result) == version:
        # The CurseForge step can clear B14 and nothing else; the rest is pre-release's work.
        rows = blocking_states(result, attempt, True)
        other = ["%s is %s" % row for row in rows if row[0] != "B14"]
        if other or not rows:
            return "stale", "the re-check %s is blocked by more than the CurseForge page: %s" % (
                folder, listed(other) or "its verdict is %s, with every row clear" % result.get("verdict"))
    if result and not why:
        moved = [p for p in tree_diff(repo, rev(repo, str(result.get("evaluated_head") or "-"))) or ["?"]
                 if not p.startswith(RECORD_DIR)]
        why = ["changed since the record: %s" % listed(moved)] if moved else []
    if why:
        if not pushed:
            return "publish", "HEAD has commits origin's %s does not, and no clean after-bump record: %s" % (
                default, why[0])
        return "curseforge", "%s is pushed; no clean after-bump record: %s" % (label, why[0])
    if not pushed:
        return "record", "the clean after-bump record %s is not pushed" % folder
    return "tag", "the record %s is clean and pushed; there is no tag %s" % (folder, name)


def bump_problem(repo, sha, version):
    """Why a `Release X.Y.Z` commit no longer counts as this release's bump, or None (design 7.4)."""
    before = sha + "^"
    folder, result, why = newest_record(repo, before)
    if result is None:
        return "no ready record came before the bump: %s" % why
    if result.get("verdict") != "ready" or result.get("moment") != "check" or \
            record_version(result) != version:
        return "the record before the bump, %s, does not say ready for %s" % (folder, version)
    drift = tree_diff(repo, rev(repo, str(result.get("evaluated_head") or "-")), before)
    drift = ["?"] if drift is None else [p for p in drift if not p.startswith(RECORD_DIR)]
    if drift:
        return "changed between the ready record and the bump: %s" % listed(drift)
    more = beyond_a_bump(repo, before, sha, toc_version(repo, before), version)
    if more:
        return "the bump commit changed more than a bump does: %s" % listed(more)
    since = [p for p in tree_diff(repo, sha) if p != CF_JSON and not p.startswith(RECORD_DIR)]
    return "changed since the bump: %s" % listed(since) if since else None


# ---- the README after the bump

def history_top(text):
    """((version, whole line), index) of the first Version History row, or (None, None)."""
    lines = (text or "").split("\n")
    inside = False
    for i, line in enumerate(lines):
        if line.startswith("## "):
            inside = line.strip() == "## Version History"
        elif inside and re.match(r"^\|\s*v?\d+\.\d+\.\d+\s*\|", line):
            return (re.match(r"^\|\s*v?([\d.]+)", line).group(1), line.rstrip()), i
    return None, None


def readme_after_bump(repo, version, date=None):
    """The whole README as the bump will leave it: the new Version History row (or the row of a bump
    that was never tagged, retitled), and a version badge or line above the first section."""
    if not vkey(version):
        raise Unreadable("%r is not X.Y.Z" % version)
    text = show(repo, "HEAD", "README.md")
    if text is None:
        raise Unreadable("no README.md at HEAD")
    folder, result, why = newest_record(repo)
    if result is None:
        raise Unreadable(why)
    if record_version(result) != version:
        raise Unreadable("the newest record, %s, is for version %s, not %s"
                         % (folder, record_version(result), version))
    info = result["version"]
    notes = str(info.get("notes") or "").strip()
    if not notes:
        raise Unreadable("%s/result.json holds no release notes" % folder)
    parts = [l.strip() for l in (notes + "\n" + str(info.get("perf_note") or "")).splitlines() if l.strip()]
    cell = re.sub(r"(?<!\\)\|", r"\\|", "<br>".join(parts))
    row = "| %s | %s | %s |" % (version, date or today(), cell)

    lines = text.split("\n")
    top, at = history_top(text)
    if at is not None:
        have = top[0]
        tag = last_tag(repo)
        if rev(repo, "refs/tags/%s-release" % version):
            raise Unreadable("%s is already tagged; its row is history" % version)
        untagged = not rev(repo, "refs/tags/%s-release" % have) and (
            not tag or vkey(have) > vkey(tag["version"]))
        if untagged:
            lines[at] = row
        else:
            lines.insert(at, row)
    else:
        head = next((i for i, l in enumerate(lines) if l.strip() == "## Version History"), None)
        rule = next((i for i in range(head, len(lines)) if TABLE_SEPARATOR.match(lines[i])
                     and "|" in lines[i]), None) if head is not None else None
        if rule is None:
            raise Unreadable("the README has no Version History table")
        at = rule + 1
        lines.insert(at, row)
    header = next((l for l in reversed(lines[:at]) if l.startswith("|") and not TABLE_SEPARATOR.match(l)
                   and not re.match(r"^\|\s*v?\d", l)), "")
    if len(header.strip().strip("|").split("|")) != 3:
        raise Unreadable("the Version History table does not have the columns Version, Date, Highlights")
    old = toc_version(repo)
    for i, line in enumerate(lines):
        if line.startswith("## "):
            break
        if old and re.search(r"badge/version-|^\W*version\W", line, re.I):
            lines[i] = re.sub(r"(?<![\d.])%s(?!\d|\.\d)" % re.escape(old), version, line)
    return "\n".join(lines)


# ---- audit facts for B17

def prefix_ids(subject):
    m = ID_PREFIX.match(subject)
    return [p.strip() for p in m.group(0).rstrip().rstrip(":").split("+")] if m else []


def audit_section(repo):
    """The newest audit and the commits that name one of its deviations. A commit alone never closes
    a row (releasing-§2.B17): the checklist reads the cited lines."""
    bundles = dated_bundles(repo, "docs/audits/")
    if not bundles:
        return {"bundle": None, "note": "no audit under docs/audits/"}
    sha = last_commit(repo, bundles[-1])
    ids = set(DEVIATION_ID.findall(show(repo, "HEAD", bundles[-1] + "/02_DEVIATIONS.md") or ""))
    claimed = []
    for line in git_lines(repo, "log", "--reverse", "--no-merges", "--format=%H%x1f%s", "%s..HEAD" % sha):
        commit, subject = line.split("\x1f", 1)
        claimed += [{"id": i, "commit": short(commit), "subject": subject}
                    for i in prefix_ids(subject) if i in ids]
    return {"bundle": bundles[-1], "commit": sha, "standard_version": bundle_standard(repo, bundles[-1]),
            "claimed": claimed,
            "note": "claimed = a commit after the audit starts with the id. That alone never closes a "
                    "deviation: read its cited lines at HEAD and find the rule met (releasing-§2.B17)"}


def attempt_section(repo):
    try:
        d = load_attempt(repo)
    except Unreadable as e:
        return {"error": str(e)}
    return {"file": ATTEMPT, "version": d["version"], "interface": d["interface"], "waivers": d["waivers"],
            "open_questions": [q["id"] for q in d["questions"] if is_open(q, d["waivers"])]}


# ---- the subcommands

def print_reasons(word, reasons):
    print("\n".join([word] + reasons))
    return 1


def cmd_ready(repo, a):
    reasons = ready_reasons(repo, a)
    if reasons:
        return print_reasons("not ready", reasons)
    print("ready")
    return 0


def cmd_holds(repo, a):
    try:
        reason = hold_problem(repo, a.step, a)
    except Unreadable as e:
        reason = str(e)
    print(reason or "holds")
    return 1 if reason else 0


def cmd_state(repo, a):
    print("%s\n%s" % release_state(repo, a))
    return 0


def cmd_readme(repo, a):
    text = readme_after_bump(repo, a.version, a.date)
    sys.stdout.buffer.write(text.replace("\n", eol_of(repo, "README.md")).encode("utf-8"))
    sys.stdout.flush()
    return 0


def cmd_smoke_dirt(repo, a):
    dirty = dirty_paths(repo)
    if dirty != [SMOKE]:
        print("not only %s: %s" % (SMOKE, listed(dirty) or "the tree is clean"))
        return 1
    try:
        with open(os.path.join(repo, SMOKE), encoding="utf-8") as f:
            ok, what = results_only(show(repo, "HEAD", SMOKE), f.read())
    except OSError as e:
        ok, what = False, str(e)
    if not ok:
        print(what)
        return 1
    return print_reasons("results only", what) and 0


def read_json_input(path):
    try:
        if path == "-":
            return json.load(sys.stdin)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise Unreadable("cannot read %s: %s" % (path, e))


def cmd_questions(repo, a):
    d = load_attempt(repo)
    if a.action == "list":
        rows = [dict(q, open=is_open(q, d["waivers"]), waiting=waiting(q)) for q in d["questions"]]
        d["questions"] = [q for q in rows if (not a.open or q["open"])
                          and (not a.step or a.step in (q["apply_in"], q["asked_by"]))]
        json.dump(d, sys.stdout, indent=2, ensure_ascii=False)
        print()
        return 0
    if a.action == "add":
        if not a.step:
            raise Unreadable("questions add needs --step, the step that asks")
        items = read_json_input(a.file or "-")
        if isinstance(items, dict):
            items = items["needs_ruling"] if "needs_ruling" in items else [items]
        if not isinstance(items, list):
            raise Unreadable("questions add wants a JSON list")
        add_questions(d, a.step, items)
        done = [str(i["id"]).strip() for i in items]
    elif a.action == "answer":
        answers = read_json_input(a.file) if a.file else {i: a.answer for i in a.id or []}
        if not isinstance(answers, dict) or not answers or not all(
                isinstance(v, str) and v.strip() for v in answers.values()):
            raise Unreadable("questions answer needs --id and --answer, or --file with {\"<id>\": \"<answer>\"}")
        for qid in answers:
            find_question(d, qid)           # every id is checked before anything is written
        for qid, text in answers.items():
            find_question(d, qid).update(answer=text.strip(), date=a.date or today(), applied=False)
        done = list(answers)
    else:
        if not a.id:
            raise Unreadable("questions applied needs --id")
        for qid in a.id:
            q = find_question(d, qid)
            if not a.gone and not q.get("answer"):
                raise Unreadable("%s has no answer: nothing to mark" % qid)
            if not a.gone and q.get("blocks_release") and not asks_for_work(q["answer"]):
                raise Unreadable("%s blocks the release: only the work or a waiver closes it, not %r"
                                 % (qid, q["answer"]))
        if a.gone:
            d["questions"] = [q for q in d["questions"] if q["id"] not in a.id]
        for q in d["questions"]:
            if q["id"] in a.id:
                q["applied"] = True
        done = a.id
    save_attempt(repo, d)
    left = sum(is_open(q, d["waivers"]) for q in d["questions"])
    print("%s: %s; %d open in %s" % (a.action, ", ".join(done) or "none", left, ATTEMPT))
    return 0


def cmd_waive(repo, a):
    d = load_attempt(repo)
    if a.id not in WAIVABLE:
        q = next((q for q in d["questions"] if q["id"] == a.id), None)
        if not q or q["asked_by"] != "audit" or q["kind"] != "code":
            raise Unreadable("%s cannot be waived: only %s, or one open audit deviation by its own id, can"
                             % (a.id, " and ".join(WAIVABLE)))
    if not a.reason.strip():
        raise Unreadable("a waiver needs the owner's reason")
    d["waivers"] = [w for w in d["waivers"] if w.get("id") != a.id] + [
        {"id": a.id, "by": "owner", "date": a.date or today(), "reason": a.reason.strip()}]
    save_attempt(repo, d)
    print("waived %s in %s" % (a.id, ATTEMPT))
    return 0


def cmd_set_version(repo, a):
    if not vkey(a.version):
        raise Unreadable("%r is not X.Y.Z" % a.version)
    tag = last_tag(repo)
    if tag and vkey(a.version) <= vkey(tag["version"]):
        raise Unreadable("%s is not newer than the last release, %s" % (a.version, tag["version"]))
    notes = a.notes
    if a.notes_file:
        try:
            with open(a.notes_file, encoding="utf-8") as f:
                notes = f.read().strip()
        except OSError as e:
            raise Unreadable("cannot read %s: %s" % (a.notes_file, e))
    d = load_attempt(repo)
    chosen = {"chosen": a.version, "by": "owner", "date": a.date or today()}
    notes = notes or (d["version"] or {}).get("notes")
    if notes:
        chosen["notes"] = notes
    d["version"] = chosen
    for q in d["questions"]:
        if q["id"] == "VERSION":            # the first version of an addon with no release tag
            q.update(answer=a.version, date=chosen["date"], applied=True)
    save_attempt(repo, d)
    print("version %s, chosen by the owner, in %s" % (a.version, ATTEMPT))
    return 0


def cmd_set_interface(repo, a):
    for value, size, name in ((a.retail, 6, "--retail"), (a.forever, 5, "--forever")):
        if value and not re.match(r"^\d{%d}$" % size, value):
            raise Unreadable("%s %r is not a %d-digit Interface number" % (name, value, size))
    if not a.retail and not a.forever:
        raise Unreadable("set-interface needs --retail, --forever or both")
    d = load_attempt(repo)
    row = dict(d["interface"] or {})
    row.update({k: v for k, v in (("retail", a.retail), ("forever", a.forever)) if v})
    row.update(confirmed_by=a.by, date=a.date or today())
    d["interface"] = row
    save_attempt(repo, d)
    print("interface %s, confirmed by the %s, in %s" % (
        " and ".join(row[k] for k in ("retail", "forever") if row.get(k)), a.by, ATTEMPT))
    return 0


ADD_FORM = """add reads JSON from --file or stdin: a list of needs_ruling items, one item, or a result block:
  [{"id": "LIB-02", "kind": "%s",
    "question": "...", "evidence": "path:line", "before": "...", "after": "...",
    "recommendation": "...", "changes_files": true, "blocks_release": false}]
apply_in is set here: code goes to `fixes`, everything else back to the step that asked. A question
already there keeps its answer; one the owner left is asked again only when its evidence changed.

examples:
  prerelease.py questions add --repo P --step libka0s --file items.json
  prerelease.py questions answer --repo P --id LIB-02 --answer yes
  prerelease.py questions answer --repo P --file answers.json      {"LIB-02": "yes", "SEED-7": "leave"}
  prerelease.py questions applied --repo P --id LIB-02             the work is done, or the refusal is written down
  prerelease.py questions applied --repo P --id LIB-02 --gone      the finding is gone: remove it
  prerelease.py questions list --repo P [--open] [--step libka0s]  the attempt file as JSON
""" % " | ".join(KINDS)


def sub_parser():
    ap = argparse.ArgumentParser(prog="prerelease.py", description="The exact release questions.")
    sub = ap.add_subparsers(dest="command", required=True)
    outside = argparse.ArgumentParser(add_help=False)
    outside.add_argument("--repo", default=".")
    outside.add_argument("--roster")
    outside.add_argument("--libka0s-remote", default=LIBKA0S_REMOTE)
    outside.add_argument("--standard-version")
    outside.add_argument("--standard-url", default=STANDARD_URL)
    outside.add_argument("--standard-repo", help="a WowAddonStandards checkout; default: the roster's")
    outside.add_argument("--no-network", action="store_true")
    writes = argparse.ArgumentParser(add_help=False)
    writes.add_argument("--repo", default=".")
    writes.add_argument("--date", help="YYYY-MM-DD; default today")

    p = sub.add_parser("ready", parents=[outside], help="may this addon be bumped, or tagged?")
    p.add_argument("--version")
    p.add_argument("--after-bump", action="store_true", help="the test before the tag")
    p.set_defaults(run=cmd_ready)
    p = sub.add_parser("holds", parents=[outside], help="does a finished step still hold?")
    p.add_argument("--step", required=True, choices=STEPS)
    p.add_argument("--version", help="tests: the proposed version")
    p.add_argument("--retail", help="interface: the confirmed Retail number")
    p.add_argument("--forever", help="interface: the confirmed Forever number")
    p.set_defaults(run=cmd_holds)
    p = sub.add_parser("state", parents=[outside], help="where does an unfinished release stand?")
    p.set_defaults(run=cmd_state)
    p = sub.add_parser("readme-after-bump", parents=[writes], help="print the README the bump writes")
    p.add_argument("--version", required=True)
    p.set_defaults(run=cmd_readme)
    p = sub.add_parser("smoke-dirt", parents=[writes],
                       help="are the owner's smoke results the only uncommitted change?")
    p.set_defaults(run=cmd_smoke_dirt)
    p = sub.add_parser("questions", parents=[writes], epilog=ADD_FORM, help="the attempt file's questions",
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("add", "answer", "applied", "list"))
    p.add_argument("--step", help="add: the step that asks; list: only that step's")
    p.add_argument("--file", help="add, answer: a JSON file, or - for stdin")
    p.add_argument("--id", action="append", help="answer, applied: the question; repeatable")
    p.add_argument("--answer", help="yes | no | not now | never | leave | free text")
    p.add_argument("--gone", action="store_true", help="applied: the finding is gone, remove the question")
    p.add_argument("--open", action="store_true", help="list: only the open ones")
    p.set_defaults(run=cmd_questions)
    p = sub.add_parser("waive", parents=[writes], help="record the owner's waiver of B11, or of one audit deviation by its id")
    p.add_argument("--id", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(run=cmd_waive)
    p = sub.add_parser("set-version", parents=[writes], help="record the owner's version, or their notes")
    p.add_argument("--version", required=True)
    p.add_argument("--notes")
    p.add_argument("--notes-file")
    p.set_defaults(run=cmd_set_version)
    p = sub.add_parser("set-interface", parents=[writes], help="record confirmed Interface numbers")
    p.add_argument("--retail")
    p.add_argument("--forever")
    p.add_argument("--by", choices=("owner", "command"), default="owner")
    p.set_defaults(run=cmd_set_interface)
    return ap


SUBCOMMANDS = ("ready", "holds", "state", "readme-after-bump", "smoke-dirt", "questions", "waive",
               "set-version", "set-interface")


def addon_root(path):
    """(top level, None), or (None, why it is not an addon checkout)."""
    repo = os.path.abspath(path)
    top = (git(repo, "rev-parse", "--show-toplevel") or "").strip()
    if not top:
        return None, "not a git checkout: %s" % repo
    if not toc_files(top):
        return None, "no root .toc at HEAD in %s: not an addon checkout" % top
    return top, None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in SUBCOMMANDS:
        a = sub_parser().parse_args(argv)
        top, why = addon_root(a.repo)
        try:
            if why:
                raise Unreadable(why)
            return a.run(top, a)
        except Unreadable as e:
            print(e, file=sys.stderr)
            return 2
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--roster")
    ap.add_argument("--libka0s-remote", default=LIBKA0S_REMOTE)
    ap.add_argument("--standard-version")
    ap.add_argument("--standard-url", default=STANDARD_URL)
    ap.add_argument("--no-network", action="store_true")
    a = ap.parse_args(argv)
    top, why = addon_root(a.repo)
    if why:
        print(why, file=sys.stderr)
        return 2
    facts = collect(top, a.roster, a.libka0s_remote, a.standard_version, a.standard_url,
                    not a.no_network)
    json.dump(facts, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
