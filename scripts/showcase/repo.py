"""Repo-side reads shared by the showcase and CurseForge project commands (stdlib only).

Everything a CurseForge field is built from is read from the repo's default branch with
`git show <branch>:<path>`, never from the working tree; `dirty` tells the caller which of
those paths carry uncommitted changes so it can warn that they will not be published. A caller may
name another ref (the release's preview of a work branch); links still name the default branch.
"""

import os
import re
import subprocess
import sys
from dataclasses import dataclass

SCRIPTS = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import roster_clients  # noqa: E402

SKIN_TESTER = "LibKa0sSkinTester"
GIT_TIMEOUT = 10

_COLOR = re.compile(r"\|c[0-9A-Fa-f]{8}|\|r")
_TOC_LINE = re.compile(r"^##\s*([^:]+?)\s*:\s*(.*?)\s*$")
_FOLDER = re.compile(r"`?(?:\.\./)+([^/`]+)/?`?")


def _run(repo, *args):
    """CompletedProcess of a git command in repo, or None (no git, timeout)."""
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True,
                              timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None


def _has_ref(repo, ref):
    r = _run(repo, "rev-parse", "--verify", "--quiet", ref)
    return r is not None and r.returncode == 0


def has_commit(repo, ref):
    """True when ref names a commit in repo, so a mistyped ref is an error and not an empty read."""
    return not ref.startswith("-") and _has_ref(repo, ref + "^{commit}")


def default_branch(repo):
    """origin/HEAD's branch name; without one, whichever of master and main exists (local branch,
    then origin's), master when both do; then `init.defaultBranch`; last, master."""
    r = _run(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if r is not None and r.returncode == 0:
        name = r.stdout.decode("utf-8", "replace").strip()
        if name.startswith("origin/"):
            name = name[len("origin/"):]
        if name:
            return name
    for prefix in ("refs/heads/", "refs/remotes/origin/"):
        found = [b for b in ("master", "main") if _has_ref(repo, prefix + b)]
        if found:
            return found[0]
    r = _run(repo, "config", "--get", "init.defaultBranch")
    if r is not None and r.returncode == 0:
        name = r.stdout.decode("utf-8", "replace").strip()
        if name:
            return name
    return "master"


def clients_slug(value):
    """A roster Clients cell ('Retail · Forever', 'Retail (port pending)', ...) as roster_clients'
    slug (retail+forever, retail-pending, ...); a value already a slug, or unknown, is returned as is."""
    raw = (value or "").strip()
    return roster_clients.VALUES.get(raw.lower(), raw)


def read_at(repo, path, ref=None):
    """File text at ref (default: the default branch), bytes kept as-is; None when absent."""
    if path.startswith("./"):
        path = path[2:]
    r = _run(repo, "show", "%s:%s" % (ref or default_branch(repo), path))
    if r is None or r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", "replace")


def dirty(repo, paths):
    """The given repo-relative paths (files or folders) that have uncommitted changes, in order."""
    if not paths:
        return []
    r = _run(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *paths)
    if r is None or r.returncode != 0:
        return []
    changed = []
    entries = r.stdout.decode("utf-8", "replace").split("\0")
    i = 0
    while i < len(entries):
        e = entries[i]
        i += 1
        if len(e) < 4:
            continue
        changed.append(e[3:])
        if e[0] in "RC":  # a rename/copy is followed by its source path
            if i < len(entries) and entries[i]:
                changed.append(entries[i])
            i += 1
    out = []
    for p in paths:
        norm = os.path.normpath(p).replace(os.sep, "/")
        if any(c == norm or c.startswith(norm.rstrip("/") + "/") for c in changed):
            out.append(p)
    return out


def toc_fields(text):
    """`## Key: value` lines of a TOC, keys as written (a `# Key:` comment line is not a field)."""
    out = {}
    for line in text.splitlines():
        m = _TOC_LINE.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def plain_title(title):
    """TOC Title without WoW color codes (`|cAARRGGBB` and `|r`), the `Ka0s ` prefix kept."""
    return _COLOR.sub("", title).strip()


def display_name(title):
    """TOC Title without WoW color codes and without a leading `Ka0s `."""
    name = plain_title(title)
    if name.startswith("Ka0s "):
        name = name[len("Ka0s "):].strip()
    return name


def project_id(fields):
    """X-Curse-Project-ID as an int when it is digits only, else None."""
    raw = fields.get("X-Curse-Project-ID", "").strip()
    return int(raw) if raw.isdigit() else None


@dataclass
class RosterRow:
    name: str
    folder: str
    repo_url: str
    clients: str
    skin_preview: str
    launcher: str


def roster_path(cwd=None):
    """The roster file, found the way roster_clients looks for it; None when there is none."""
    return roster_clients.default_roster(cwd)


def _col(header, prefix):
    for i, h in enumerate(header):
        if h == prefix or h.startswith(prefix + " ") or h.startswith(prefix + "("):
            return i
    return None


def roster_rows(text):
    """Rows of the roster's addon table (header `Addon | Folder | ...`), in table order."""
    rows = []
    header = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        c = roster_clients.cells(line)
        if len(c) > 1 and c[0] == "Addon" and c[1] == "Folder":
            header = {
                "repo_url": _col(c, "Repository"),
                "clients": _col(c, "Clients"),
                "launcher": _col(c, "Launcher menu entries"),
                "skin_preview": _col(c, "Skin picker preview"),
            }
            continue
        if header is None or re.fullmatch(r"[-: |]+", line) or len(c) < 2:
            continue
        m = _FOLDER.fullmatch(c[1])
        if not m:
            continue

        def get(key, cells=c):
            i = header[key]
            return cells[i] if i is not None and i < len(cells) else ""

        rows.append(RosterRow(name=c[0], folder=m.group(1), repo_url=get("repo_url"),
                              clients=get("clients"), skin_preview=get("skin_preview"),
                              launcher=get("launcher")))
    return rows


def scope(word_list, rows, cwd_folder):
    """Rows a command runs on: `all` (minus the Skin Tester), named folders, or the cwd addon.

    Raises ValueError naming any word that is not a roster folder, or when no word is given
    and the cwd is not a roster addon.
    """
    words = [w for w in word_list if w.strip()]
    if not words:
        if cwd_folder:
            for r in rows:
                if r.folder.lower() == cwd_folder.lower():
                    return [r]
        raise ValueError("the working directory (%s) is not a roster addon; name the addons or "
                         "pass all" % (cwd_folder or "none"))
    if any(w.lower() == "all" for w in words):
        return [r for r in rows if r.folder != SKIN_TESTER]
    by_folder = {r.folder.lower(): r for r in rows}
    unknown = [w for w in words if w.lower() not in by_folder]
    if unknown:
        raise ValueError("not in the roster: %s" % ", ".join(unknown))
    out = []
    for w in words:
        r = by_folder[w.lower()]
        if r not in out:
            out.append(r)
    return out


def vendored_libs(repo):
    """Folder names under libs/, plus Ace3 when any libs/Ace* folder exists."""
    libs = os.path.join(repo, "libs")
    try:
        names = {n for n in os.listdir(libs) if os.path.isdir(os.path.join(libs, n))}
    except OSError:
        return set()
    if any(n.startswith("Ace") for n in names):
        names.add("Ace3")
    return names
