"""CurseForge project settings: the repo's desired state, `docs/curseforge.json`, and the diff (stdlib only).

Both sides use one flat field vocabulary. The command spec reads the live author site into a
`live.json` with these keys (any key it could not read is left out):

  name, summary, description, license          General / License / Description tabs
  slug                                         General tab Slug (read only: compared, never written)
  sourceUrl                                    Source tab repository URL
  githubLink                                   the GitHub social link (follows the roster)
  mainCategory, additionalCategories           General tab categories
  allowComments, unlisted, projectPages        General tab checkboxes
  thirdPartyDistribution                       License tab checkbox
  automaticPackaging                           Source tab checkbox
  wiki, donation, socials (type + url, GitHub included), relations (project + type)
  categoryList                                 optional: every category the dropdown offers

`desired` builds the same keys from the default branch (`git show <branch>:<path>`): the name from
the README's H1 (the title at the top, e.g. "Loot History (Retail and Forever)"), summary and license
from the TOC, the description from the README with absolute links, the source URL and
GitHub link from the roster, and every other field from `docs/curseforge.json`. A key `desired`
leaves out is unmanaged: the command neither compares nor writes it. Values that must not be
written (a summary over 256 characters, say) are listed in `desired()["refused"]`.

The logo is not read back from the site: `desired()["logo"]` carries the repo file's sha256 and the
sha256 recorded in `docs/curseforge.json` at the last upload, and `diff` compares those two.

A release shows the page as it will be: `desired(ref=, readme_text=)` reads a work branch and the
README the bump will write, while links still name the default branch. `approval` keeps the rows the
owner was shown, each with its expected value, and `gate` says which of them an apply may still write.
"""

import datetime
import difflib
import hashlib
import html
import os
import re
import urllib.parse

from showcase import readme, repo

SCHEMA_VERSION = 1
SUMMARY_MAX = 256
NAME_MAX = 128

FLAG_KEYS = ("allowComments", "unlisted", "projectPages", "thirdPartyDistribution",
             "automaticPackaging")
CF_KEYS = {"schemaVersion", "categories", "flags", "wiki", "donation", "socials", "relations", "logo"}
RELATION_TYPES = {"Dependencies": "Required Dependency", "OptionalDeps": "Optional Dependency"}

# Row order of `diff`, which is also the order the tabs are visited in.
FIELDS = ("name", "slug", "summary", "mainCategory", "additionalCategories", "allowComments", "unlisted",
          "projectPages", "wiki", "donation", "githubLink", "socials", "logo", "license",
          "thirdPartyDistribution", "sourceUrl", "automaticPackaging", "relations", "description")

_H1 = re.compile(r"^#[ \t]+(.+?)[ \t]*#*[ \t]*$")
_FENCE = re.compile(r"^[ \t]{0,3}(```|~~~)")
_SHA = re.compile(r"[0-9a-f]{64}")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_GITHUB = re.compile(r"github\.com[:/]+([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


# ---------------------------------------------------------------- docs/curseforge.json

def _is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def validate_cfjson(data, categories):
    """Errors in a docs/curseforge.json (schema v1); category names checked when `categories` is given."""
    if not isinstance(data, dict):
        return ["docs/curseforge.json must hold a JSON object"]
    errors = []
    if data.get("schemaVersion") != SCHEMA_VERSION:
        errors.append("schemaVersion must be %d, got %r" % (SCHEMA_VERSION, data.get("schemaVersion")))
    for key in sorted(set(data) - CF_KEYS):
        errors.append("unknown key %r" % key)

    if "categories" in data:
        cats = data["categories"]
        if not isinstance(cats, dict):
            errors.append("categories must be an object with main and additional")
        else:
            for key in sorted(set(cats) - {"main", "additional"}):
                errors.append("categories: unknown key %r" % key)
            names = []
            if "main" in cats:
                if not isinstance(cats["main"], str) or not cats["main"]:
                    errors.append("categories.main must be a category name")
                else:
                    names.append(cats["main"])
            if "additional" in cats:
                if not _is_str_list(cats["additional"]):
                    errors.append("categories.additional must be a list of category names")
                else:
                    names.extend(cats["additional"])
                    if cats.get("main") in cats["additional"]:
                        errors.append("categories: %r is both main and additional" % cats["main"])
            if categories is not None:
                known = set(categories)
                for n in names:
                    if n not in known:
                        errors.append("categories: %r is not a CurseForge category" % n)

    if "flags" in data:
        flags = data["flags"]
        if not isinstance(flags, dict):
            errors.append("flags must be an object")
        else:
            for key, value in flags.items():
                if key not in FLAG_KEYS:
                    errors.append("flags: unknown flag %r" % key)
                elif not isinstance(value, bool):
                    errors.append("flags.%s must be true or false" % key)

    if "wiki" in data and not isinstance(data["wiki"], str):
        errors.append("wiki must be a URL string (\"\" for none)")
    if "donation" in data and not (data["donation"] is None or isinstance(data["donation"], (str, dict))):
        errors.append("donation must be null, a string or an object")

    if "socials" in data:
        socials = data["socials"]
        if not isinstance(socials, list):
            errors.append("socials must be a list of {type, url}")
        else:
            for i, s in enumerate(socials):
                if not (isinstance(s, dict) and isinstance(s.get("type"), str) and s["type"]
                        and isinstance(s.get("url"), str) and s["url"]):
                    errors.append("socials[%d] must be {type, url}" % i)
                elif s["type"].lower() == "github":
                    errors.append("socials[%d]: the GitHub link follows the roster; leave it out" % i)

    if "relations" in data:
        rel = data["relations"]
        if not isinstance(rel, list):
            errors.append("relations must be a list of {project, type}")
        else:
            for i, r in enumerate(rel):
                if not (isinstance(r, dict) and isinstance(r.get("project"), str) and r["project"]
                        and isinstance(r.get("type"), str) and r["type"]):
                    errors.append("relations[%d] must be {project, type}" % i)

    if "logo" in data:
        logo = data["logo"]
        if not isinstance(logo, dict):
            errors.append("logo must be {sha256, date}")
        else:
            if not (isinstance(logo.get("sha256"), str) and _SHA.fullmatch(logo["sha256"])):
                errors.append("logo.sha256 must be 64 lowercase hex digits")
            if "date" in logo and not (isinstance(logo["date"], str) and _DATE.fullmatch(logo["date"])):
                errors.append("logo.date must be YYYY-MM-DD")
    return errors


def seed_from_live(live, logo_sha):
    """A docs/curseforge.json from a live read, so the first apply touches only repo-sourced fields."""
    out = {"schemaVersion": SCHEMA_VERSION}
    cats = {}
    if "mainCategory" in live:
        cats["main"] = live["mainCategory"]
    if "additionalCategories" in live:
        cats["additional"] = list(live["additionalCategories"] or [])
    if cats:
        out["categories"] = cats
    flags = {k: bool(live[k]) for k in FLAG_KEYS if k in live and live[k] is not None}
    if flags:
        out["flags"] = flags
    if "wiki" in live:
        out["wiki"] = live["wiki"] or ""
    if "donation" in live:
        out["donation"] = live["donation"]
    if "socials" in live:
        out["socials"] = [{"type": s["type"], "url": s["url"]} for s in live["socials"] or []
                          if str(s.get("type", "")).lower() != "github"]
    if "relations" in live:
        out["relations"] = [{"project": r["project"], "type": r["type"]} for r in live["relations"] or []]
    if logo_sha:
        out["logo"] = {"sha256": logo_sha, "date": datetime.date.today().isoformat()}
    return out


def seed_relations(toc, vendored):
    """Relations from TOC Dependencies / OptionalDeps, minus every library vendored under libs/."""
    skip = {v.lower() for v in vendored}
    out, seen = [], set()
    for key, kind in RELATION_TYPES.items():
        for name in (toc.get(key) or "").split(","):
            name = name.strip()
            if not name or name.lower() in skip or name.lower() in seen:
                continue
            seen.add(name.lower())
            out.append({"project": name, "type": kind})
    return out


# ---------------------------------------------------------------- desired state

def toc_name(repo_dir, branch=None):
    """The addon TOC on the default branch: `<Folder>.toc` when present, else the first `*.toc`."""
    r = repo._run(repo_dir, "ls-tree", "--name-only", branch or repo.default_branch(repo_dir))
    if r is None or r.returncode != 0:
        return None
    tocs = sorted(n for n in r.stdout.decode("utf-8", "replace").splitlines() if n.lower().endswith(".toc"))
    want = os.path.basename(os.path.realpath(repo_dir)).lower() + ".toc"
    for n in tocs:
        if n.lower() == want:
            return n
    return tocs[0] if tocs else None


def _roster_row(repo_dir, roster_text=None):
    if roster_text is None:
        path = repo.roster_path(repo_dir)
        if not path:
            return None
        try:
            with open(path, encoding="utf-8") as f:
                roster_text = f.read()
        except OSError:
            return None
    folder = os.path.basename(os.path.realpath(repo_dir)).lower()
    for row in repo.roster_rows(roster_text):
        if row.folder.lower() == folder:
            return row
    return None


def _owner_repo(repo_dir, repo_url):
    m = _GITHUB.search(repo_url or "")
    if m:
        return "%s/%s" % (m.group(1), m.group(2))
    r = repo._run(repo_dir, "remote", "get-url", "origin")
    if r is not None and r.returncode == 0:
        m = _GITHUB.search(r.stdout.decode("utf-8", "replace").strip())
        if m:
            return "%s/%s" % (m.group(1), m.group(2))
    return None


def logo_path(repo_dir):
    return "media/logos/%s.logo.png" % os.path.basename(os.path.realpath(repo_dir)).lower()


def logo_sha(repo_dir, branch=None):
    """sha256 of the logo file on the default branch, or None when there is none."""
    r = repo._run(repo_dir, "show", "%s:%s" % (branch or repo.default_branch(repo_dir), logo_path(repo_dir)))
    if r is None or r.returncode != 0:
        return None
    return hashlib.sha256(r.stdout).hexdigest()


def readme_title(text):
    """The README's first ATX H1 (`# Title`), outside fenced code, or None."""
    fenced = False
    for line in (text or "").splitlines():
        if _FENCE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = _H1.match(line)
        if m:
            return m.group(1).strip() or None
    return None


def expected_slug(toc_title):
    """The Ka0s slug form: `ka0s-` plus the TOC Title's name without `Ka0s `, kebab-cased, a joined
    word split where its case turns ("Ka0s Loot History" -> "ka0s-loot-history", "Ka0s TradeCraft"
    -> "ka0s-trade-craft", "Ka0s KickCD" -> "ka0s-kick-cd")."""
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", repo.display_name(toc_title))
    words = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return "ka0s-" + words if words else None


def desired(repo_dir, cf, roster_text=None, ref=None, readme_text=None):
    """The CurseForge fields the repo's default branch asks for (see module doc); absent = unmanaged.

    `ref` reads another branch instead, and `readme_text` stands in for its README. Both are for a
    preview: absolute links name the default branch either way, since that is where they will live."""
    branch = repo.default_branch(repo_dir)
    ref = ref or branch
    want, refused = {}, {}

    toc = toc_name(repo_dir, ref)
    fields = repo.toc_fields(repo.read_at(repo_dir, toc, ref) or "") if toc else {}
    text = readme_text if readme_text is not None else repo.read_at(repo_dir, "README.md", ref)
    title = readme_title(text) if text is not None else None
    if title:
        want["name"] = title
        if len(title) > NAME_MAX:
            refused["name"] = "README H1 is %d characters, over CurseForge's %d" % (len(title), NAME_MAX)
    elif text is not None:
        refused["name"] = "README.md has no H1 (`# <Name> (<Clients>)`) to name the project by"
    if fields.get("Title"):
        slug = expected_slug(fields["Title"])
        if slug:
            want["slug"] = slug
    if fields.get("Notes"):
        want["summary"] = fields["Notes"]
        if len(want["summary"]) > SUMMARY_MAX:
            refused["summary"] = ("TOC Notes is %d characters, over CurseForge's %d"
                                  % (len(want["summary"]), SUMMARY_MAX))
    if fields.get("X-License"):
        want["license"] = fields["X-License"]

    row = _roster_row(repo_dir, roster_text)
    repo_url = row.repo_url if row else ""
    if repo_url:
        want["sourceUrl"] = repo_url
        want["githubLink"] = repo_url

    if text is not None:
        owner_repo = _owner_repo(repo_dir, repo_url)
        if owner_repo:
            want["description"] = readme.absolutize_links(text, owner_repo, branch)
        else:
            want["description"] = text
            refused["description"] = "cannot tell the GitHub owner/repo (no roster row, no github origin)"

    if cf:
        errors = validate_cfjson(cf, None)
        if errors:
            refused["curseforge.json"] = "; ".join(errors)
        cats = cf.get("categories") if isinstance(cf.get("categories"), dict) else {}
        if "main" in cats:
            want["mainCategory"] = cats["main"]
        if "additional" in cats:
            want["additionalCategories"] = list(cats["additional"] or [])
        flags = cf.get("flags") if isinstance(cf.get("flags"), dict) else {}
        for k in FLAG_KEYS:
            if k in flags:
                want[k] = flags[k]
        for k in ("wiki", "donation", "relations"):
            if k in cf:
                want[k] = cf[k]
        if "socials" in cf:
            want["socials"] = list(cf["socials"] or [])
        if isinstance(cf.get("logo"), dict):
            sha = logo_sha(repo_dir, ref)
            want["logo"] = {"path": logo_path(repo_dir), "sha256": sha,
                            "recorded": cf["logo"].get("sha256")}
            if sha is None:
                refused["logo"] = "no %s on %s" % (logo_path(repo_dir), ref)

    if refused:
        want["refused"] = refused
    return want


# ---------------------------------------------------------------- diff


def _pairs(items, keys):
    return sorted(tuple(str(i.get(k, "")).strip() for k in keys) for i in items or [] if isinstance(i, dict))


def _socials_live(live):
    """Live socials without the GitHub link, which is its own field."""
    return [s for s in live.get("socials") or [] if str(s.get("type", "")).lower() != "github"]


# CurseForge re-serializes a saved description: it joins soft-wrapped lines, writes `*` bullets as
# `-` and `_x_` as `*x*`, drops table padding and fence languages, turns `...` into an ellipsis,
# decodes `%2F`, adds a trailing `/` to some links, repeats a URL whose link text is the URL, and
# writes bold, code and links inside table cells as HTML. None of that changes what the page says,
# so the description is compared as its words and URLs, not its Markdown.
_TAG_A = re.compile(r'<a\b[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', re.S | re.I)
_TAG_IMG = re.compile(r'<img\b[^>]*>', re.I)
_ATTR = re.compile(r'\b(src|alt)="([^"]*)"', re.I)
_MD_LINK = re.compile(r'!?\[([^\]]*)\]\(\s*<?([^)\s>]*)>?(?:\s+"[^"]*")?\s*\)')
_TOKEN = re.compile(r"(?:https?://|#)[^\s<>()\[\]\"']+|[^\W_]+(?:['\u2019][^\W_]+)*")


def _img_words(m):
    attrs = dict((k.lower(), v) for k, v in _ATTR.findall(m.group(0)))
    return " %s %s " % (attrs.get("alt", ""), attrs.get("src", ""))


def description_tokens(text):
    """The words and link targets a description shows, in order, Markdown and HTML markup removed."""
    s = urllib.parse.unquote(html.unescape((text or "").replace("\r\n", "\n")))
    s = re.sub(r"<(https?://[^>\s]+)>", r" \1 ", s)
    s = _TAG_A.sub(lambda m: " %s %s " % (m.group(2), m.group(1)), s)
    s = _TAG_IMG.sub(_img_words, s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"(?m)^\s*(```|~~~).*$", " ", s)
    s = _MD_LINK.sub(lambda m: " %s %s " % (m.group(1), m.group(2)), s)
    s = s.replace("\u2026", "...").replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    out = []
    for tok in _TOKEN.findall(s):
        if tok.startswith(("http://", "https://", "#")):
            tok = tok.rstrip(".,;:!?*_`").rstrip("/")
            if not tok or tok == "#" or (out and out[-1] == tok):
                continue
        else:
            tok = tok.replace("\u2019", "'")
        out.append(tok)
    return out


def _token_diff(live_value, want_value):
    """A unified diff of the description's words, a few per line, for the check table."""
    a, b = description_tokens(live_value), description_tokens(want_value)
    lines = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        ctx = " ".join(a[max(0, i1 - 4):i1])
        lines.append("@@ ... %s\n" % ctx)
        if i2 > i1:
            lines.append("-%s\n" % " ".join(a[i1:i2]))
        if j2 > j1:
            lines.append("+%s\n" % " ".join(b[j1:j2]))
    return "".join(lines)


def _same(field, live_value, want_value):
    if field == "description":
        return description_tokens(live_value) == description_tokens(want_value)
    if field == "additionalCategories":
        return sorted(live_value or []) == sorted(want_value or [])
    if field == "socials":
        return _pairs(live_value, ("type", "url")) == _pairs(want_value, ("type", "url"))
    if field == "relations":
        return _pairs(live_value, ("project", "type")) == _pairs(want_value, ("project", "type"))
    if field in ("wiki", "sourceUrl", "githubLink"):
        return (live_value or "").strip().rstrip("/") == (want_value or "").strip().rstrip("/")
    if field == "license":
        return _license_key(live_value) == _license_key(want_value)
    return live_value == want_value


def _license_key(name):
    """The License tab names its options in full ("MIT License"); the TOC's X-License is the short
    name ("MIT"). Compare without case and without a trailing "License"."""
    key = (name or "").strip().lower()
    return key[:-len(" license")].strip() if key.endswith(" license") else key


def _live_value(live, field):
    if field == "socials":
        return _socials_live(live) if "socials" in live else None
    if field == "githubLink" and "githubLink" not in live:
        for s in live.get("socials") or []:
            if str(s.get("type", "")).lower() == "github":
                return s.get("url")
        return None
    return live.get(field)


def _was_read(live, field):
    """True when live.json carries the field (a key left out was not read from the page)."""
    if field == "githubLink":
        return "githubLink" in live or "socials" in live
    return field in live


def _category_refusal(live, field, value):
    known = live.get("categoryList")
    if not known:
        return None
    names = [value] if field == "mainCategory" else list(value or [])
    bad = [n for n in names if n not in set(known)]
    return ("not a CurseForge category: %s" % ", ".join(bad)) if bad else None


def diff(live, want):
    """Per-field rows {field, live, repo, action}; action is same, update, unmanaged, unread
    (a managed field live.json left out: it was never read, so it is never written) or refused: <why>.
    The slug is never `update`: a live slug off the Ka0s form is reported as `refused: ...` for the
    owner to fix by hand, since changing it moves the project's URL."""
    refused = want.get("refused") or {}
    rows = []
    for field in FIELDS:
        live_value = _live_value(live, field)
        row = {"field": field, "live": live_value, "repo": want.get(field)}
        if field in refused:
            row["action"] = "refused: " + refused[field]
        elif field not in want:
            row["action"] = "unmanaged"
        elif field != "logo" and not _was_read(live, field):
            row["action"] = "unread"
        elif field == "slug":
            row["action"] = ("same" if live_value == want["slug"] else
                             "refused: never written (it is the project URL); the Ka0s form is %s, "
                             "change it by hand only if the owner wants the URL moved" % want["slug"])
        elif field == "logo":
            logo = want["logo"]
            row["live"] = logo.get("recorded")
            row["repo"] = logo.get("sha256")
            row["action"] = "same" if logo.get("sha256") == logo.get("recorded") else "update"
        else:
            why = (_category_refusal(live, field, want[field])
                   if field in ("mainCategory", "additionalCategories") else None)
            if why:
                row["action"] = "refused: " + why
            else:
                row["action"] = "same" if _same(field, live_value, want[field]) else "update"
        if field == "description" and row["action"] == "update":
            row["diff"] = _token_diff(live_value, want[field])
        rows.append(row)
    if "curseforge.json" in refused:
        rows.append({"field": "curseforge.json", "live": None, "repo": None,
                     "action": "refused: " + refused["curseforge.json"]})
    return rows


# ---------------------------------------------------------------- the owner's yes

def description_hash(text):
    """sha256 of the words and link targets, so it matches exactly when `diff` calls two texts the same."""
    return hashlib.sha256("\n".join(description_tokens(text)).encode("utf-8")).hexdigest()


def _expected(row):
    return description_hash(row["repo"]) if row["field"] == "description" else row["repo"]


def approval(addon, rows, preview=False):
    """What a yes to these rows allows: each `update` field with the value it will be set to.

    With `preview` (a README that is not merged yet) the description is listed even when the page
    already matches, because it is the one field the bump always changes."""
    fields = {}
    for row in rows:
        shown = row["action"] == "update"
        if preview and row["field"] == "description" and row["action"] == "same":
            shown = True
        if shown:
            fields[row["field"]] = _expected(row)
    return {"schemaVersion": SCHEMA_VERSION, "addon": addon, "fields": fields}


def validate_approval(data, addon):
    """Errors in an approval file; any error means nothing may be written from it."""
    if not isinstance(data, dict):
        return ["the approval must hold a JSON object"]
    errors = []
    if data.get("schemaVersion") != SCHEMA_VERSION:
        errors.append("approval: schemaVersion must be %d, got %r" % (SCHEMA_VERSION, data.get("schemaVersion")))
    if data.get("addon") != addon:
        errors.append("approval: it is for %r, not %r" % (data.get("addon"), addon))
    fields = data.get("fields")
    if not isinstance(fields, dict):
        return errors + ["approval: fields must be an object"]
    for key in sorted(set(fields) - (set(FIELDS) - {"slug"})):
        errors.append("approval: %r is not a field that can be written" % key)
    if "description" in fields and not (isinstance(fields["description"], str)
                                        and _SHA.fullmatch(fields["description"])):
        errors.append("approval: description must be a sha256")
    return errors


def gate(rows, approved):
    """Rows against the owner's yes: `write`, the fields to set now, and `left`, every difference
    that must stay as it is, with the reason. A field that already matches is in neither."""
    fields = approved["fields"]
    write, left = [], []
    for row in rows:
        field, action = row["field"], row["action"]
        why = None
        if action == "update":
            if field not in fields:
                why = "new difference: it was not in the approved list"
            elif _expected(row) != fields[field]:
                why = "new difference: the repo value is not the approved one"
            else:
                write.append(field)
        elif action == "unread":
            why = "unread: the live value was never seen"
        elif action != "same" and field in fields:
            why = "approved, but now %s" % action
        if why:
            left.append({"field": field, "reason": why})
    return {"write": write, "left": left}
