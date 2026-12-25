#!/usr/bin/env python3
"""The mechanical facts behind /dev-copilot:wow-pre-release-check, as JSON (releasing-§2, §3).

Usage: prerelease.py [--repo <addon checkout>] [--roster <ADDONS.md>]
                     [--libka0s-remote <url or path>] [--standard-version X.Y.Z | --standard-url <url>]
                     [--no-network]

Read-only: it runs git reads and, unless --no-network, one `git ls-remote` (the newest LibKa0s tag)
and one HTTP GET (the standard's index title). It never fetches, writes, commits or tags. It answers
the checks a script can answer the same way every time; the judgment calls (doc drift, the CurseForge
page, the upgrade test, the bugs, whether a diff touches a hot path) stay in the command.

Every section is computed from HEAD, not the working tree (the release is cut from HEAD; a dirty tree
is releasing-§2.B1's business, read without the check's own docs/pre-release-checklist/ record). A section that cannot be computed carries "error" instead of guessing.
Exit 0 with the JSON on stdout; exit 2 when --repo is not a git checkout with a root TOC.
"""

import argparse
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
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--roster")
    ap.add_argument("--libka0s-remote", default=LIBKA0S_REMOTE)
    ap.add_argument("--standard-version")
    ap.add_argument("--standard-url", default=STANDARD_URL)
    ap.add_argument("--no-network", action="store_true")
    a = ap.parse_args(argv)
    repo = os.path.abspath(a.repo)
    top = (git(repo, "rev-parse", "--show-toplevel") or "").strip()
    if not top:
        print("not a git checkout: %s" % repo, file=sys.stderr)
        return 2
    if not toc_files(top):
        print("no root .toc at HEAD in %s: not an addon checkout" % top, file=sys.stderr)
        return 2
    facts = collect(top, a.roster, a.libka0s_remote, a.standard_version, a.standard_url,
                    not a.no_network)
    json.dump(facts, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
