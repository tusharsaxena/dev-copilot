"""`showcase.json` load/save, validation and capture matching (stdlib only).

`validate` checks schema version 1 of `media/screenshots/showcase.json` as the screenshot-showcase
design describes it and returns error strings (empty list = valid). Errors about a slide name the
slide id, so the owner can find the entry to fix.

`match_captures` maps the owner's raw captures in `media/screenshots/captures/raw/` to shot ids: first
by case-insensitive file stem against each shot's `file` (so `01-Hero.PNG` and `01-hero.jpg` both
match `01-hero.png`), then by number prefix (`04-WoWScrnShot_….png` is the checklist's shot 4), then,
once every plain shot has its capture, the unnumbered files go to the skins in modification-time
order (the checklist's skin lines are unnumbered); anything left takes the unmatched files in
modification-time order, the one guess, which it reports as `time-order`.

`move_to_raw` moves raw captures an older version left directly in `media/screenshots/captures/`
(image files, and any folder but `raw/` and `crops/`) into `captures/raw/`, their sibling.
"""

import json
import os
import re
import subprocess

LAYOUTS = ("title", "callouts", "strip", "skins")
_ACCENT = re.compile(r"^#[0-9a-fA-F]{6}$")
CAPTURES_DIR = "media/screenshots/captures"
RAW_DIR = CAPTURES_DIR + "/raw"        # the owner's raw captures
CLEANED_DIR = CAPTURES_DIR + "/cleaned"  # working copies of raw/ under each shot's name: crop reads these
CROPS_DIR = CAPTURES_DIR + "/crops"    # the cleaned crops and their QC sheets, raw/'s sibling
# Files in captures/raw/ that count as captures; anything else (Thumbs.db, desktop.ini) is ignored.
CAPTURE_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".tga", ".tif", ".tiff", ".webp")
# Layouts that draw a capture and carry callout cards: (min, max) callouts.
_CALLOUT_COUNTS = {"callouts": (1, 5), "strip": (4, 4)}
SKIN_STYLES = ("fan", "grid")
GRID_MAX_CARDS = 4


def move_to_raw(repo_dir: str) -> list:
    """Move raw captures left in captures/ itself (by versions before 2.21.0) into captures/raw/.

    Image files and every folder except `raw/`, `cleaned/` and `crops/` move; dotfiles stay. Returns the names
    moved. Nothing moves onto a name that already exists in raw/ (that one is reported, not moved).
    """
    cap = os.path.join(repo_dir, CAPTURES_DIR)
    raw = os.path.join(repo_dir, RAW_DIR)
    if not os.path.isdir(cap):
        return []
    moved = []
    for name in sorted(os.listdir(cap)):
        src = os.path.join(cap, name)
        if name.startswith(".") or name in ("raw", "cleaned", "crops"):
            continue
        if os.path.isfile(src) and os.path.splitext(name)[1].lower() not in CAPTURE_EXT:
            continue
        os.makedirs(raw, exist_ok=True)
        dst = os.path.join(raw, name)
        if os.path.exists(dst):
            continue
        os.rename(src, dst)
        moved.append(name)
    return moved


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def file_eol(path: str) -> str:
    """The line terminator a file at `path` should be written with.

    The repo's declared `eol` attribute wins (every addon repo pins `* text=auto eol=crlf`, and the
    kit's eol test checks each tracked file against it); with none declared, the existing file's
    endings are kept; a new file with no declaration gets LF.
    """
    folder = os.path.dirname(os.path.abspath(path)) or "."
    try:
        r = subprocess.run(["git", "-C", folder, "check-attr", "eol", "--", os.path.basename(path)],
                           capture_output=True, text=True, timeout=10)
        value = r.stdout.strip().rsplit(": ", 1)[-1] if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        value = ""
    if value == "crlf":
        return "\r\n"
    if value == "lf":
        return "\n"
    try:
        with open(path, "rb") as f:
            return "\r\n" if b"\r\n" in f.read() else "\n"
    except OSError:
        return "\n"


def write_json(path: str, data) -> None:
    """`data` as indented JSON, written with the line endings `file_eol` picks for `path`."""
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    with open(path, "w", encoding="utf-8", newline=file_eol(path)) as f:
        f.write(text)


def save(path: str, data: dict) -> None:
    write_json(path, data)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _validate_shots(shots, errors: list) -> set:
    ids = set()
    if not isinstance(shots, list):
        errors.append("shots: must be a list")
        return ids
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append("shots[%d]: must be an object" % i)
            continue
        sid = shot.get("id")
        if not _nonempty_str(sid):
            errors.append("shots[%d]: id must be a non-empty string" % i)
            continue
        if sid in ids:
            errors.append("shot %s: duplicate id" % sid)
        ids.add(sid)
        if not _nonempty_str(shot.get("file")):
            errors.append("shot %s: file must be a non-empty string" % sid)
    return ids


def _validate_callouts(name: str, layout: str, callouts, errors: list, targets: bool = True) -> None:
    if layout not in _CALLOUT_COUNTS:
        if callouts is not None and not isinstance(callouts, list):
            errors.append("%s: callouts must be a list" % name)
        if not isinstance(callouts, list):
            return
    else:
        lo, hi = _CALLOUT_COUNTS[layout]
        if not isinstance(callouts, list):
            errors.append("%s: a %s slide needs a callouts list" % (name, layout))
            return
        if not lo <= len(callouts) <= hi:
            want = "exactly %d" % lo if lo == hi else "%d to %d" % (lo, hi)
            errors.append("%s: a %s slide has %s callouts, got %d" % (name, layout, want, len(callouts)))
    for j, c in enumerate(callouts):
        where = "%s: callouts[%d]" % (name, j)
        if not isinstance(c, dict):
            errors.append("%s must be an object" % where)
            continue
        if not _nonempty_str(c.get("title")):
            errors.append("%s: title must be a non-empty string" % where)
        if "text" in c and not isinstance(c["text"], str):
            errors.append("%s: text must be a string" % where)
        t = c.get("target")
        if not targets and t is None:
            continue
        if not (isinstance(t, list) and len(t) == 2 and all(_is_num(v) for v in t)):
            errors.append("%s: target must be [x, y] fractions" % where)
        elif not all(0 <= v <= 1 for v in t):
            errors.append("%s: target %s is outside [0, 1]" % (where, t))


def crop_ok(crop) -> bool:
    """A crop setting: "auto" (detect the window edge) or [x, y, w, h] non-negative integers."""
    return crop == "auto" or (isinstance(crop, list) and len(crop) == 4
                              and all(_is_int(v) and v >= 0 for v in crop))


def _validate_skins_crop(sk: dict, errors: list) -> None:
    """`skins.crop`: one crop for every skin capture, or a map skin key -> crop (a key missing from
    it is "auto"). Skin captures name no slide, so this is the only place their crop can be set."""
    crop = sk.get("crop")
    if crop is None:
        return
    if isinstance(crop, dict):
        shots = sk.get("shots") if isinstance(sk.get("shots"), dict) else {}
        for key, value in crop.items():
            if key not in shots:
                errors.append("skins.crop: %r names no skin in skins.shots" % key)
            elif not crop_ok(value):
                errors.append('skins.crop.%s: must be "auto" or [x, y, w, h] non-negative integers' % key)
    elif not crop_ok(crop):
        errors.append('skins.crop: must be "auto", [x, y, w, h] non-negative integers, or a map skin key -> crop')


def _validate_slide(i: int, s, shot_ids: set, seen: set, errors: list) -> str | None:
    if not isinstance(s, dict):
        errors.append("slides[%d]: must be an object" % i)
        return None
    sid = s.get("id")
    if not _nonempty_str(sid):
        errors.append("slides[%d]: id must be a non-empty string" % i)
        sid = "#%d" % i
    elif sid in seen:
        errors.append("slide %s: duplicate id" % sid)
    seen.add(sid)
    name = "slide %s" % sid
    layout = s.get("layout")
    if layout not in LAYOUTS:
        errors.append("%s: layout %r is not one of %s" % (name, layout, ", ".join(LAYOUTS)))
        layout = None
    shot = s.get("shot")
    if shot is None:
        if layout in _CALLOUT_COUNTS:
            errors.append("%s: a %s slide needs a shot" % (name, layout))
    elif shot not in shot_ids:
        errors.append("%s: shot %r names no shot id" % (name, shot))
    if not crop_ok(s.get("crop", "auto")):
        errors.append('%s: crop must be "auto" or [x, y, w, h] non-negative integers' % name)
    headline = s.get("headline")
    if headline is None:
        if layout in _CALLOUT_COUNTS:
            errors.append("%s: headline is required (two strings)" % name)
    elif not (isinstance(headline, list) and len(headline) == 2 and all(isinstance(h, str) for h in headline)):
        errors.append("%s: headline must be two strings" % name)
    for key in ("kicker", "body"):
        if key in s and not isinstance(s[key], str):
            errors.append("%s: %s must be a string" % (name, key))
    style = s.get("style")
    if style is not None and (layout != "skins" or style not in SKIN_STYLES):
        errors.append("%s: style is for a skins slide and is one of %s, got %r" % (name, ", ".join(SKIN_STYLES), style))
    if layout == "skins":
        callouts = s.get("callouts")
        if callouts is not None and style != "grid":
            errors.append("%s: only a grid skins slide takes callouts" % name)
        elif isinstance(callouts, list) and len(callouts) > GRID_MAX_CARDS:
            errors.append("%s: a grid skins slide has 0 to %d callouts, got %d" % (name, GRID_MAX_CARDS, len(callouts)))
        _validate_callouts(name, layout, callouts, errors, targets=False)
    elif layout:
        _validate_callouts(name, layout, s.get("callouts"), errors)
    return layout


def validate(data: dict) -> list[str]:
    if not isinstance(data, dict):
        return ["showcase.json must be a JSON object"]
    errors: list[str] = []
    if data.get("schemaVersion") != 1:
        errors.append("schemaVersion must be 1, got %r" % data.get("schemaVersion"))
    addon = data.get("addon")
    if not isinstance(addon, dict):
        errors.append("addon: must be an object")
    else:
        if not _nonempty_str(addon.get("name")):
            errors.append("addon.name must be a non-empty string")
        if not (isinstance(addon.get("accent"), str) and _ACCENT.match(addon["accent"])):
            errors.append("addon.accent must be #rrggbb, got %r" % addon.get("accent"))
    shot_ids = _validate_shots(data.get("shots"), errors)
    slides = data.get("slides")
    if not isinstance(slides, list) or not slides:
        errors.append("slides: must be a non-empty list")
        return errors
    seen: set = set()
    layouts = [_validate_slide(i, s, shot_ids, seen, errors) for i, s in enumerate(slides)]
    titles = [i for i, lay in enumerate(layouts) if lay == "title"]
    if len(titles) != 1:
        errors.append("slides: exactly one title slide is required, found %d" % len(titles))
    if layouts[0] != "title":
        errors.append("slides: the title slide must be first")
    skins = [i for i, lay in enumerate(layouts) if lay == "skins"]
    if len(skins) > 1:
        errors.append("slides: at most one skins slide, found %d" % len(skins))
    if skins and skins[-1] != len(layouts) - 1:
        errors.append("slides: the skins slide must be last")
    if skins:
        sk = data.get("skins")
        if not (isinstance(sk, dict) and isinstance(sk.get("shots"), dict) and sk["shots"]):
            errors.append("skins: a skins slide needs skins.shots (skin key -> capture file)")
    if isinstance(data.get("skins"), dict):
        _validate_skins_crop(data["skins"], errors)
    return errors


# A capture's number prefix: `01-WoWScrnShot_….png`, `4_x.png`, `05 quests.png`. The checklist numbers
# the shots from 1, so the owner may keep WoW's own file name and only put the number in front.
_NUMBER_PREFIX = re.compile(r"^(\d+)(?=[-_ .])")


def _number(name: str):
    m = _NUMBER_PREFIX.match(name)
    return int(m.group(1)) if m else None


def match_captures(shots: list[dict], files: list[tuple[str, float]]
                   ) -> tuple[dict[str, str], list[str], dict[str, str]]:
    """Map shot id -> capture file name, and say how each pair was made.

    `files` is (name, mtime); dotfiles are ignored. A shot whose id starts `skin:` is a skin capture.
    In order: (1) `name`: the file stem is the shot's stem, any case and extension; (2) `number`: a
    plain shot takes the one file whose number prefix is its checklist number (the number its `file`
    starts with, else its 1-based place among the plain shots); (3) `skin-order`: once every plain
    shot has its capture, the unnumbered files, in modification-time order, go to the skins in the
    file's skins order (the checklist's skin lines are unnumbered); (4) `time-order`: anything still
    unmatched takes the next spare file by modification time. Only `time-order` is a guess.
    """
    errors: list[str] = []
    files = [(n, t) for n, t in files if not n.startswith(".")]
    by_stem: dict[str, list[str]] = {}
    for name, _ in files:
        by_stem.setdefault(os.path.splitext(name)[0].lower(), []).append(name)
    duplicated = set()
    for stem, names in by_stem.items():
        if len(names) > 1:
            duplicated.update(names)
            errors.append("captures %s share the stem %r; keep one" % (", ".join(sorted(names)), stem))
    mapping: dict[str, str] = {}
    how: dict[str, str] = {}
    used: set = set()
    ambiguous: set = set()  # shots whose stem or number matches several files: already an error
    for shot in shots:
        names = by_stem.get(os.path.splitext(shot.get("file", ""))[0].lower(), [])
        if len(names) == 1:
            mapping[shot["id"]], how[shot["id"]] = names[0], "name"
            used.add(names[0])
        elif names:
            ambiguous.add(shot["id"])

    def spare():
        return sorted((t, n) for n, t in files if n not in used and n not in duplicated)

    plain = [s for s in shots if not str(s.get("id", "")).startswith("skin:")]
    skins = [s for s in shots if str(s.get("id", "")).startswith("skin:")]
    by_number: dict[int, list[str]] = {}
    for _, name in spare():
        if _number(name) is not None:
            by_number.setdefault(_number(name), []).append(name)
    for place, shot in enumerate(plain, 1):
        if shot["id"] in mapping or shot["id"] in ambiguous:
            continue
        own = _number(shot.get("file", ""))
        names = by_number.get(place if own is None else own, [])
        if len(names) == 1:
            mapping[shot["id"]], how[shot["id"]] = names[0], "number"
            used.add(names[0])
        elif names:
            ambiguous.add(shot["id"])
            errors.append("captures %s share the number %d; keep one"
                          % (", ".join(sorted(names)), place if own is None else own))
    if all(s["id"] in mapping or s["id"] in ambiguous for s in plain):
        unnumbered = [n for _, n in spare() if _number(n) is None]
        for shot in skins:
            if shot["id"] in mapping or shot["id"] in ambiguous or not unnumbered:
                continue
            name = unnumbered.pop(0)
            mapping[shot["id"]], how[shot["id"]] = name, "skin-order"
            used.add(name)
    rest = spare()
    missing = []
    for shot in shots:
        if shot["id"] in mapping or shot["id"] in ambiguous:
            continue
        if rest:
            mapping[shot["id"]], how[shot["id"]] = rest.pop(0)[1], "time-order"
        else:
            missing.append(shot["id"])
    if missing:
        errors.append("no capture for shot(s): %s" % ", ".join(missing))
    # Keep the mapping in shot order.
    order = [s["id"] for s in shots if s["id"] in mapping]
    return {i: mapping[i] for i in order}, errors, {i: how[i] for i in order}
