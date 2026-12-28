#!/usr/bin/env python3
"""`ka0s-showcase`: the screenshot-showcase and CurseForge-project helper (stdlib side).

Every subcommand prints one JSON object on stdout. Exit codes:
  0  ok
  1  internal error: a bug in this helper (the JSON's `errors` names it; the traceback is on stderr)
  2  usage error, invalid input or a failed check (the JSON's `errors` says which)
  3  the render venv is missing or incomplete (run `venv-ensure --yes` with the owner's OK)
  4  refused: a source file has uncommitted changes (`dirty` lists them)
  5  the subcommand's module is not built in this version

  scope [--roster PATH] [all | <Addon>...]   roster rows in scope, with each repo's path
  validate <repo>                            check media/screenshots/showcase.json
  match <repo>                               map media/screenshots/captures/raw/ files to shots
  readme-screenshots <repo> <items.json> [--hero <url> --hero-alt <alt>]
                                             rewrite the README's ## Screenshots section in place;
                                             --hero also puts that image below the badges
  describe <repo> [--ref R] [--readme FILE]  the CurseForge description: the default branch's README
                                             with absolute links (refuses on a dirty README or TOC)
  staleness <repo>                           UI commits (core/ modules/ settings/ ui/ *.xml, not
                                             libs/ or tests/) from capture.commit to HEAD
  cf-desired <repo> [--ref R] [--readme FILE]
                                             the CurseForge project fields the repo wants
  cf-diff <repo> <live.json> [--ref R] [--readme FILE] [--save-approval FILE | --approved FILE]
                                             those fields against a live read. --ref reads another
                                             branch and --readme stands in for its README (a preview;
                                             links still name the default branch). --save-approval
                                             writes each changing field with its expected value;
                                             --approved adds `write` (the fields still as approved)
                                             and `left` (every other difference), and refuses the
                                             preview options
  cf-seed <repo> <live.json> [--write]       a docs/curseforge.json seeded from a live read, plus
                                             relations suggested by the TOC; --write creates the file
                                             (refused when it already exists)
  venv-status                                what the render venv holds
  venv-ensure [--yes]                        create / complete the render venv
  crop|render|anim|social <repo>             render steps; re-exec under the venv's Python
                                             (gif: an alias of anim)
  anim-check <file> [--like <file>]          what a showcase animation holds; fails when it is not
                                             animated, or (without --like) not under the size limit,
                                             or (with --like) differs from that file in format,
                                             size or total time; re-execs under the venv's Python
"""

import argparse
import json
import os
import re
import subprocess
import sys
import traceback

HERE = os.path.dirname(os.path.realpath(__file__))
SCRIPTS = os.path.dirname(HERE)
# Run as a script, this folder is sys.path[0]; swap it for scripts/ so the package imports by name
# and nothing in here can shadow a stdlib module.
if sys.path and os.path.realpath(sys.path[0] or ".") == HERE:
    sys.path[0] = SCRIPTS
elif SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from showcase import readme, repo, spec, venvboot  # noqa: E402

EXIT_OK, EXIT_INTERNAL, EXIT_ERR, EXIT_VENV, EXIT_DIRTY, EXIT_UNBUILT = 0, 1, 2, 3, 4, 5

SHOWCASE_JSON = "media/screenshots/showcase.json"
CAPTURES_DIR = spec.RAW_DIR
CF_JSON = "docs/curseforge.json"
RENDER_COMMANDS = ("crop", "render", "anim", "gif", "social")
# The addon's UI code for the staleness count: these folders and any *.xml, never libs/ or tests/.
UI_PATHSPECS = ("core/", "modules/", "settings/", "ui/", ":(glob)**/*.xml",
                ":(exclude)libs/", ":(exclude)Libs/", ":(exclude)tests/")
# Subcommand -> function in showcase.render (built in SS-07); each takes the repo path, returns a dict.
RENDER_ENTRY = {"crop": "crop_all", "render": "render_all", "anim": "anim_all", "gif": "anim_all",
                "social": "social_all"}

_GITHUB = re.compile(r"github\.com[:/]+([\w.-]+)/([\w.-]+?)(?:\.git)?/?$")


class CliError(Exception):
    def __init__(self, message, code=EXIT_ERR, **extra):
        super().__init__(message)
        self.code = code
        self.extra = extra


def _emit(obj, out=None):
    print(json.dumps(obj, indent=2, ensure_ascii=False), file=out or sys.stdout)


def _repo_path(path):
    p = os.path.realpath(path)
    if not os.path.isdir(p):
        raise CliError("not a directory: %s" % path)
    return p


def _load_showcase(repo_dir):
    path = os.path.join(repo_dir, SHOWCASE_JSON)
    if not os.path.isfile(path):
        raise CliError("no %s in %s" % (SHOWCASE_JSON, repo_dir), path=path)
    try:
        data = spec.load(path)
    except (OSError, ValueError) as e:
        raise CliError("cannot read %s: %s" % (path, e), path=path)
    if not isinstance(data, dict):
        raise CliError("%s must hold a JSON object" % path, path=path)
    return path, data


# ---------------------------------------------------------------- subcommands

def cmd_scope(args):
    roster = args.roster or repo.roster_path()
    if not roster or not os.path.isfile(roster):
        raise CliError("roster not found (pass --roster or set KA0S_GIT)")
    with open(roster, encoding="utf-8") as f:
        rows = repo.roster_rows(f.read())
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    cwd_folder = os.path.basename(top.stdout.strip()) if top.returncode == 0 else None
    try:
        chosen = repo.scope(args.targets, rows, cwd_folder)
    except ValueError as e:
        raise CliError(str(e))
    # Roster folders are written relative to standards/, two levels below the checkouts' parent.
    base = os.path.realpath(os.path.join(os.path.dirname(roster), "..", ".."))
    addons = []
    for r in chosen:
        path = os.path.join(base, r.folder)
        entry = {"name": r.name, "folder": r.folder, "path": path, "repoUrl": r.repo_url,
                 "clients": r.clients, "skinPreview": r.skin_preview, "launcher": r.launcher,
                 "projectId": None}
        if os.path.isdir(path):
            toc = _toc_name(path)
            text = repo.read_at(path, toc) if toc else None
            entry["projectId"] = repo.project_id(repo.toc_fields(text)) if text else None
        addons.append(entry)
    return EXIT_OK, {"ok": True, "roster": roster, "addons": addons}


def cmd_validate(args):
    repo_dir = _repo_path(args.repo)
    path, data = _load_showcase(repo_dir)
    errors = spec.validate(data)
    return (EXIT_ERR if errors else EXIT_OK), {"ok": not errors, "path": path, "errors": errors}


def _skin_shots(data):
    skins = data.get("skins") if isinstance(data.get("skins"), dict) else {}
    shots = skins.get("shots") if isinstance(skins.get("shots"), dict) else {}
    return [{"id": "skin:%s" % k, "file": v} for k, v in shots.items() if isinstance(v, str)]


def cmd_match(args):
    repo_dir = _repo_path(args.repo)
    _, data = _load_showcase(repo_dir)
    moved = spec.move_to_raw(repo_dir)
    cap_dir = os.path.join(repo_dir, CAPTURES_DIR)
    if not os.path.isdir(cap_dir):
        raise CliError("no captures folder %s" % cap_dir, captures=cap_dir)
    files = []
    for name in os.listdir(cap_dir):
        p = os.path.join(cap_dir, name)
        # The renderer reads image files only; Thumbs.db, desktop.ini and the like never match.
        if os.path.isfile(p) and os.path.splitext(name)[1].lower() in spec.CAPTURE_EXT:
            files.append((name, os.path.getmtime(p)))
    shots = [s for s in data.get("shots", []) if isinstance(s, dict) and "id" in s]
    mapping, errors, how = spec.match_captures(shots + _skin_shots(data), files)
    skins = {k[len("skin:"):]: v for k, v in mapping.items() if k.startswith("skin:")}
    plain = {k: v for k, v in mapping.items() if not k.startswith("skin:")}
    # How each pair was made (name, number, skin-order, time-order); only time-order is a guess.
    matched_by = {(k[len("skin:"):] if k.startswith("skin:") else k): v for k, v in how.items()}
    used = set(mapping.values())
    unused = sorted(n for n, _ in files if n not in used and not n.startswith("."))
    return (EXIT_ERR if errors else EXIT_OK), {
        "ok": not errors, "captures": cap_dir, "mapping": plain, "skins": skins,
        "matchedBy": matched_by, "guessed": sorted(k for k, v in matched_by.items() if v == "time-order"),
        "unused": unused, "movedToRaw": moved, "errors": errors}


def cmd_readme_screenshots(args):
    repo_dir = _repo_path(args.repo)
    try:
        with open(args.items, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError) as e:
        raise CliError("cannot read %s: %s" % (args.items, e))
    if not isinstance(raw, list):
        raise CliError("%s must hold a JSON list of {caption, url, alt}" % args.items)
    try:
        items = [readme.ScreenshotItem(caption=i["caption"], url=i["url"], alt=i.get("alt", i["caption"]))
                 for i in raw]
    except (KeyError, TypeError) as e:
        raise CliError("bad item in %s: %s" % (args.items, e))
    path = os.path.join(repo_dir, "README.md")
    try:
        with open(path, encoding="utf-8", newline="") as f:
            before = f.read()
    except OSError as e:
        raise CliError("cannot read %s: %s" % (path, e))
    after = readme.rewrite_screenshots(before, items)
    if args.hero:
        after = readme.set_hero(after, args.hero, args.hero_alt or "")
    if after != before:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(after)
    return EXIT_OK, {"ok": True, "path": path, "changed": after != before, "items": len(items),
                     "hero": args.hero}


def _toc_name(repo_dir, branch=None):
    """The addon TOC on the default branch: `<Folder>.toc` when present, else the first `*.toc`."""
    r = repo._run(repo_dir, "ls-tree", "--name-only", branch or repo.default_branch(repo_dir))
    if r is None or r.returncode != 0:
        return None
    tocs = sorted(n for n in r.stdout.decode("utf-8", "replace").splitlines() if n.lower().endswith(".toc"))
    want = os.path.basename(repo_dir).lower() + ".toc"
    for n in tocs:
        if n.lower() == want:
            return n
    return tocs[0] if tocs else None


def _owner_repo(repo_dir):
    """`owner/repo` from origin's URL, else from the roster row whose folder is this repo."""
    r = repo._run(repo_dir, "remote", "get-url", "origin")
    if r is not None and r.returncode == 0:
        m = _GITHUB.search(r.stdout.decode("utf-8", "replace").strip())
        if m:
            return "%s/%s" % (m.group(1), m.group(2))
    roster = repo.roster_path(repo_dir)
    if roster:
        with open(roster, encoding="utf-8") as f:
            for row in repo.roster_rows(f.read()):
                if row.folder.lower() == os.path.basename(repo_dir).lower():
                    m = _GITHUB.search(row.repo_url)
                    if m:
                        return "%s/%s" % (m.group(1), m.group(2))
    raise CliError("cannot tell the GitHub owner/repo of %s (no github origin, no roster row)" % repo_dir)


def _source_ref(args, repo_dir):
    """(the default branch, the ref to read): --ref when given, checked, else the default branch."""
    branch = repo.default_branch(repo_dir)
    if args.ref is None:
        return branch, branch
    if not repo.has_commit(repo_dir, args.ref):
        raise CliError("no such branch or commit in %s: %s" % (repo_dir, args.ref))
    return branch, args.ref


def _readme_text(args):
    """The --readme file's text, or None when the option is not given."""
    if args.readme is None:
        return None
    try:
        with open(args.readme, encoding="utf-8", newline="") as f:
            return f.read()
    except (OSError, ValueError) as e:
        raise CliError("cannot read %s: %s" % (args.readme, e))


def cmd_describe(args):
    repo_dir = _repo_path(args.repo)
    branch, ref = _source_ref(args, repo_dir)
    toc = _toc_name(repo_dir, ref)
    dirty = repo.dirty(repo_dir, ["README.md"] + ([toc] if toc else []))
    if dirty:
        raise CliError("uncommitted changes in %s; commit and merge them to %s first, the description "
                       "is published from %s" % (", ".join(dirty), branch, branch),
                       code=EXIT_DIRTY, dirty=dirty)
    text = _readme_text(args)
    if text is None:
        text = repo.read_at(repo_dir, "README.md", ref)
    if text is None:
        raise CliError("no README.md on %s" % ref)
    owner_repo = _owner_repo(repo_dir)
    return EXIT_OK, {"ok": True, "branch": branch, "ref": ref, "toc": toc, "repo": owner_repo,
                     "description": readme.absolutize_links(text, owner_repo, branch)}


def cmd_staleness(args):
    """Commits since `capture.commit` (up to HEAD) that touched UI code; informational only."""
    repo_dir = _repo_path(args.repo)
    if not os.path.isfile(os.path.join(repo_dir, SHOWCASE_JSON)):
        return EXIT_OK, {"ok": True, "present": False, "commit": None, "date": None, "ui_commits": None}
    _, data = _load_showcase(repo_dir)
    cap = data.get("capture") if isinstance(data.get("capture"), dict) else {}
    commit, date = cap.get("commit"), cap.get("date")
    result = {"present": True, "commit": commit, "date": date, "ui_commits": None}
    if not isinstance(commit, str) or not commit.strip():
        return EXIT_ERR, dict(result, ok=False, errors=["%s has no capture.commit" % SHOWCASE_JSON])
    r = repo._run(repo_dir, "rev-list", "--count", "%s..HEAD" % commit.strip(), "--", *UI_PATHSPECS)
    if r is None or r.returncode != 0:
        why = r.stderr.decode("utf-8", "replace").strip() if r is not None else "git did not run"
        return EXIT_ERR, dict(result, ok=False, errors=[
            "capture.commit %s does not resolve in this repo: %s" % (commit, why)])
    return EXIT_OK, dict(result, ok=True, ui_commits=int(r.stdout.decode().strip() or 0))


def _cfproject():
    try:
        import showcase.cfproject as cfproject
    except ModuleNotFoundError as e:
        if e.name != "showcase.cfproject":
            raise
        raise CliError("the CurseForge project module is not built in this version", code=EXIT_UNBUILT)
    return cfproject


def _cf_json(repo_dir, ref):
    text = repo.read_at(repo_dir, CF_JSON, ref)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError as e:
        raise CliError("%s on %s is not JSON: %s" % (CF_JSON, ref, e))


def cmd_cf_desired(args):
    cfproject = _cfproject()
    repo_dir = _repo_path(args.repo)
    branch, ref = _source_ref(args, repo_dir)
    want = cfproject.desired(repo_dir, _cf_json(repo_dir, ref), ref=ref, readme_text=_readme_text(args))
    toc = _toc_name(repo_dir, ref)
    return EXIT_OK, {"ok": True, "branch": branch, "ref": ref, "desired": want,
                     "dirty": repo.dirty(repo_dir, ["README.md", CF_JSON] + ([toc] if toc else []))}


def _approval(cfproject, path, addon):
    """An approval file, checked; a bad one is an error, so nothing is ever written from it."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise CliError("cannot read %s: %s" % (path, e))
    errors = cfproject.validate_approval(data, addon)
    if errors:
        raise CliError("; ".join(errors), path=path)
    return data


def cmd_cf_diff(args):
    cfproject = _cfproject()
    repo_dir = _repo_path(args.repo)
    addon = os.path.basename(repo_dir)
    if args.approved is not None and (args.ref or args.readme or args.save_approval):
        raise CliError("--approved is for apply, which publishes the default branch as merged; it takes "
                       "no --ref, --readme or --save-approval")
    branch, ref = _source_ref(args, repo_dir)
    approved = _approval(cfproject, args.approved, addon) if args.approved is not None else None
    try:
        with open(args.live, encoding="utf-8") as f:
            live = json.load(f)
    except (OSError, ValueError) as e:
        raise CliError("cannot read %s: %s" % (args.live, e))
    if not isinstance(live, dict):
        raise CliError("%s must hold a JSON object" % args.live)
    text = _readme_text(args)
    rows = cfproject.diff(live, cfproject.desired(repo_dir, _cf_json(repo_dir, ref), ref=ref,
                                                  readme_text=text))
    head = repo._run(repo_dir, "rev-parse", ref + "^{commit}")
    out = {"ok": True, "addon": addon, "branch": branch, "ref": ref,
           "commit": head.stdout.decode().strip() if head is not None and head.returncode == 0 else None,
           "preview": text is not None or ref != branch, "rows": rows}
    if args.save_approval:
        spec.write_json(args.save_approval, cfproject.approval(addon, rows, preview=text is not None))
        out["approval"] = args.save_approval
    if approved is not None:
        out.update(cfproject.gate(rows, approved))
    return EXIT_OK, out


def cmd_cf_seed(args):
    cfproject = _cfproject()
    repo_dir = _repo_path(args.repo)
    try:
        with open(args.live, encoding="utf-8") as f:
            live = json.load(f)
    except (OSError, ValueError) as e:
        raise CliError("cannot read %s: %s" % (args.live, e))
    if not isinstance(live, dict):
        raise CliError("%s must hold a JSON object" % args.live)
    path = os.path.join(repo_dir, CF_JSON)
    if args.write and os.path.exists(path):
        raise CliError("%s already exists; seeding never overwrites it" % path, path=path)
    seed = cfproject.seed_from_live(live, cfproject.logo_sha(repo_dir))
    errors = cfproject.validate_cfjson(seed, live.get("categoryList") or None)
    toc = _toc_name(repo_dir)
    fields = repo.toc_fields(repo.read_at(repo_dir, toc) or "") if toc else {}
    have = {str(r.get("project", "")).lower() for r in seed.get("relations", [])}
    suggested = [r for r in cfproject.seed_relations(fields, repo.vendored_libs(repo_dir))
                 if r["project"].lower() not in have]
    written = False
    if args.write and not errors:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        spec.write_json(path, seed)
        written = True
    return (EXIT_ERR if errors else EXIT_OK), {
        "ok": not errors, "path": path, "written": written, "curseforge": seed,
        "suggestedRelations": suggested, "errors": errors}


def cmd_venv_status(args):
    st = venvboot.status()
    return EXIT_OK, dict(st, ready=venvboot.ready(st))


def _in_venv():
    return os.path.realpath(sys.prefix) == os.path.realpath(venvboot.venv_dir())


def _ensure_venv(argv):
    """Return when already under the venv's Python; else re-exec `cli.py argv` with it."""
    if not _in_venv():
        py = venvboot.venv_python()
        if not os.path.isfile(py):
            raise CliError("the render venv %s is missing; run `ka0s-showcase venv-ensure` and, with the "
                           "owner's OK, `venv-ensure --yes`" % venvboot.venv_dir(), code=EXIT_VENV)
        sys.stdout.flush()
        os.execv(py, [py, os.path.realpath(__file__), *argv])


def _incomplete_venv(e):
    return CliError("the render venv is incomplete: %s (run `ka0s-showcase venv-ensure`)" % e,
                    code=EXIT_VENV)


def cmd_render_step(args, argv):
    _ensure_venv(argv)
    try:
        import showcase.render as render
    except ImportError as e:
        if getattr(e, "name", None) == "showcase.render":
            raise CliError("%s is not built in this version" % args.cmd, code=EXIT_UNBUILT)
        raise _incomplete_venv(e)
    fn = getattr(render, RENDER_ENTRY[args.cmd], None)
    if fn is None:
        raise CliError("%s is not built in this version" % args.cmd, code=EXIT_UNBUILT)
    result = fn(_repo_path(args.repo))
    ok = not (isinstance(result, dict) and result.get("errors"))
    return (EXIT_OK if ok else EXIT_ERR), result


def _inspect(path):
    """`anim.inspect` of `path`; an unreadable file is a CliError, a venv without Pillow exit 3."""
    from showcase import anim
    try:
        return anim.inspect(path)
    except ImportError as e:
        raise _incomplete_venv(e)
    except (OSError, ValueError, SyntaxError, EOFError) as e:  # what Pillow raises on a bad file
        raise CliError("cannot read %s: %s" % (path, e), path=path)


def cmd_anim_check(args, argv):
    _ensure_venv(argv)
    from showcase import anim
    found = _inspect(args.file)
    fits = anim.fits(found["bytes"])
    errors = []
    if found["frames"] < 2:
        errors.append("%s is not animated (1 frame)" % args.file)
    if args.like:
        # Not the frame count or bytes: Pillow merges equal neighboring slides, a site may re-encode.
        want = _inspect(args.like)
        errors += ["%s is %s, but %s in %s" % (key, found[key], want[key], args.like)
                   for key in ("format", "width", "height", "totalMs") if found[key] != want[key]]
    elif not fits:
        errors.append("%s is %d bytes; it must be under %d" % (args.file, found["bytes"], anim.LIMIT))
    ok = not errors
    return (EXIT_OK if ok else EXIT_ERR), dict(found, ok=ok, fits=fits, errors=errors)


# ---------------------------------------------------------------- entry point

def _parser():
    p = argparse.ArgumentParser(prog="ka0s-showcase")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scope")
    s.add_argument("--roster")
    s.add_argument("targets", nargs="*")
    for name in ("validate", "match", "staleness") + RENDER_COMMANDS:
        sub.add_parser(name).add_argument("repo")
    for name in ("describe", "cf-desired", "cf-diff"):
        s = sub.add_parser(name)
        s.add_argument("repo")
        s.add_argument("--ref")
        s.add_argument("--readme")
        if name == "cf-diff":
            s.add_argument("live")
            s.add_argument("--save-approval", dest="save_approval")
            s.add_argument("--approved")
    s = sub.add_parser("anim-check")
    s.add_argument("file")
    s.add_argument("--like")
    s = sub.add_parser("readme-screenshots")
    s.add_argument("repo")
    s.add_argument("items")
    s.add_argument("--hero")
    s.add_argument("--hero-alt", dest="hero_alt")
    s = sub.add_parser("cf-seed")
    s.add_argument("repo")
    s.add_argument("live")
    s.add_argument("--write", action="store_true")
    sub.add_parser("venv-status")
    sub.add_parser("venv-ensure").add_argument("--yes", action="store_true")
    return p


COMMANDS = {
    "scope": cmd_scope, "validate": cmd_validate, "match": cmd_match,
    "readme-screenshots": cmd_readme_screenshots, "describe": cmd_describe,
    "staleness": cmd_staleness, "cf-desired": cmd_cf_desired, "cf-diff": cmd_cf_diff,
    "cf-seed": cmd_cf_seed,
    "venv-status": cmd_venv_status,
}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:  # argparse already printed usage on stderr
        return EXIT_OK if e.code == 0 else EXIT_ERR
    if args.cmd == "venv-ensure":
        return venvboot.ensure(args.yes)
    try:
        if args.cmd in RENDER_COMMANDS:
            code, result = cmd_render_step(args, argv)
        elif args.cmd == "anim-check":
            code, result = cmd_anim_check(args, argv)
        else:
            code, result = COMMANDS[args.cmd](args)
    except CliError as e:
        _emit(dict({"ok": False, "errors": [str(e)]}, **e.extra))
        return e.code
    except Exception as e:  # a bug: still print JSON, and the traceback for whoever fixes it
        traceback.print_exc(file=sys.stderr)
        _emit({"ok": False, "errors": ["internal error: %s: %s" % (type(e).__name__, e)]})
        return EXIT_INTERNAL
    _emit(result)
    return code


if __name__ == "__main__":
    sys.exit(main())
