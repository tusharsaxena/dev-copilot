"""Render the showcase deck of one addon repo (needs Pillow and Playwright: runs in the venv only).

The CLI re-execs `crop|render|anim|social <repo>` under the venv's Python and calls the matching
function here; each returns a JSON-able report (`errors` non-empty means the step failed).

- `crop_all`: match the captures in `media/screenshots/captures/raw/` (read-only: never written) to
  shots (as `ka0s-showcase match` does), copy each to `captures/cleaned/` under its shot's name
  (`_clean`: the working copy the command may rename or fix), cut each cleaned copy to its window
  (the slide's `crop`: `"auto"` or `[x, y, w, h]`) into
  `media/screenshots/captures/crops/<shot-id>.png` (a later slide on the same shot with another
  crop: `<shot-id>--<slide-id>.png`; skin captures: `skin-<key>.png`; committed
  with the captures), check every box (`crop.qc`: each side on the window's own edge, one window per
  box) with a zoomed edge sheet per crop in `captures/crops/qc/`, and record `capture.commit`
  (`git rev-parse HEAD`) and `capture.date` in `showcase.json`. A `showcase/crops/` folder left by
  an older build is removed: the crops are rebuilt in the new place.
- `render_all`: `crop_all` (keeping an existing capture stamp: only `crop` moves it), then a blurred, darkened backdrop from the hero capture, each slide's HTML
  (`slides.build_slide_html`) rendered by headless Chromium at 1920x1080 to `<NN>-<slug>.png`, a JPEG
  beside it with the quality stepped down from 92 until it is <= 1.9 MB, then `social_all` and
  `anim_all`.
- `anim_all` (`anim`, alias `gif`): the animated deck from the rendered slide PNGs, encoded in
  parallel worker processes: `showcase.webp` and `showcase.gif`, fitted under `anim.LIMIT` by
  `anim.choose`, and `showcase-hires.webp` and `.gif` (`anim.HIRES`: every slide, no limit). The old
  regular pair is removed first (by `render_all` too), so a failed build leaves none to upload.
- `social_all`: `social-preview.png`, 1280x640, the title slide re-laid out at 2:1 and scaled; over
  GitHub's 1 MB social-preview limit it is re-saved with a 256-color palette, and a warning names it
  when even that is over.

Only the JPEGs are held to the 1.9 MB budget and only the regular animations to `anim.LIMIT`; the
slide PNGs are the animations' frames and the archive copy, and carry no budget.

Slide pages are written to a temporary folder and opened with `page.goto(file://...)`, not
`page.set_content`: a `set_content` page lives at about:blank, which Chromium forbids from loading
the `file://` crops, logo and fonts.
"""

import dataclasses
import datetime
import hashlib
import itertools
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SCRIPTS = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from showcase import anim, crop, repo, skindefs, slides, spec  # noqa: E402

SHOWCASE_JSON = "media/screenshots/showcase.json"
CAPTURES_DIR = "media/screenshots/captures"
RAW_DIR = spec.RAW_DIR
CLEANED_DIR = spec.CLEANED_DIR
SOURCES = "sources.json"                # in cleaned/: each copy's raw sha256
OUT_DIR = "media/screenshots/showcase"
CROPS_DIR = CAPTURES_DIR + "/crops"     # committed with the captures
LEGACY_CROPS_DIR = OUT_DIR + "/crops"   # where builds before 2.19.0 put them
QC_DIR = CROPS_DIR + "/qc"
FONTS_DIR = "libs/LibKa0s/media/fonts"
LOGOS_DIR = "media/logos"
SKINDEF_FILES = ("libs/LibKa0s/SkinDefs.lua", "libs/LibKa0s/SkinDefsOthers.lua")

SLIDE_W, SLIDE_H = 1920, 1080
SOCIAL_W, SOCIAL_H = 1280, 640
BUDGET = 1_900_000  # each slide JPEG
SOCIAL_BUDGET = 1_000_000  # GitHub's social preview limit ("less than 1 MB")
JPEG_QUALITIES = tuple(range(92, 39, -4))
BACKDROP_W = 960
BACKDROP_BLUR = 18
BACKDROP_DIM = 0.7
ANIM_REGULAR = ("showcase.webp", "showcase.gif")             # fitted under anim.LIMIT
ANIM_HIRES = ("showcase-hires.webp", "showcase-hires.gif")   # in anim.HIRES order
MAX_WORKERS = 12
CAPTURE_EXT = spec.CAPTURE_EXT
_SLIDE_FILE = re.compile(r"^\d{2}-.+\.(png|jpg)$")
_LEADING_NN = re.compile(r"^\d+[-_ ]*")

# Laid over the title slide for the 2:1 social card (rendered 1920x960, scaled to 1280x640).
_SOCIAL_CSS = ("html,body,.slide{height:960px}.count{display:none}.left{top:180px}"
               ".title-win{top:170px;max-height:720px}.title-win.fit{--by:170px;--bh:720px}")


class RenderError(Exception):
    pass


# ---------------------------------------------------------------- inputs

def _paths(repo_dir: str) -> dict:
    root = Path(repo_dir)
    return {"json": root / SHOWCASE_JSON, "captures": root / RAW_DIR,
            "out": root / OUT_DIR, "crops": root / CROPS_DIR,
            "legacy_crops": root / LEGACY_CROPS_DIR, "qc": root / QC_DIR, "cleaned": root / CLEANED_DIR}


def _load(repo_dir: str) -> dict:
    p = _paths(repo_dir)["json"]
    if not p.is_file():
        raise RenderError("no %s in %s" % (SHOWCASE_JSON, repo_dir))
    data = spec.load(str(p))
    errors = spec.validate(data)
    if errors:
        raise RenderError("showcase.json is invalid: " + "; ".join(errors))
    return data


def _skin_shots(data: dict) -> list[dict]:
    sk = data.get("skins") if isinstance(data.get("skins"), dict) else {}
    shots = sk.get("shots") if isinstance(sk.get("shots"), dict) else {}
    return [{"id": "skin:%s" % k, "file": v} for k, v in shots.items() if isinstance(v, str)]


def _match(repo_dir: str, data: dict) -> dict:
    """shot id (or `skin:<key>`) -> capture path; raises RenderError on any matching error."""
    spec.move_to_raw(repo_dir)
    cap = _paths(repo_dir)["captures"]
    if not cap.is_dir():
        raise RenderError("no captures folder %s" % cap)
    files = [(f.name, f.stat().st_mtime) for f in cap.iterdir()
             if f.is_file() and f.suffix.lower() in CAPTURE_EXT]
    mapping, errors, _ = spec.match_captures(list(data.get("shots", [])) + _skin_shots(data), files)
    if errors:
        raise RenderError("; ".join(errors))
    return {k: cap / v for k, v in mapping.items()}


def _clean(repo_dir: str, data: dict, captures: dict) -> tuple[dict, list, list]:
    """Working copies of the matched raw captures in captures/cleaned/, named for their shot (the
    shot's `file` stem, or `skin-<key>`, with the raw file's extension). raw/ is only ever read: a
    copy is made when it is missing or its raw capture's content changed since the last copy (the
    owner replaced it), and is otherwise kept, so a fix made in cleaned/ (a rename, a swapped pair)
    survives a re-crop. `cleaned/sources.json` records each copy's raw sha256; mtimes prove nothing,
    since a git checkout sets them in any order. Without a record (an older showcase), a copy that
    differs from its raw is kept when git has both committed unchanged, and otherwise the newer file
    wins. Returns shot id -> cleaned path, the names copied this time, and the names kept that way."""
    p = _paths(repo_dir)
    p["cleaned"].mkdir(parents=True, exist_ok=True)
    record = p["cleaned"] / SOURCES
    try:
        old = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    old = old if isinstance(old, dict) else {}
    sources, kept = {}, []
    stems = {s["id"]: Path(s["file"]).stem for s in data.get("shots", [])
             if isinstance(s, dict) and isinstance(s.get("file"), str) and "id" in s}
    out, copied = {}, []
    for shot_id, src in captures.items():
        stem = ("skin-" + shot_id[len("skin:"):]) if shot_id.startswith("skin:") else stems.get(shot_id, shot_id)
        dst = p["cleaned"] / (stem + src.suffix.lower())
        digest = _sha256(src)
        if not dst.exists():
            stale = True
        elif dst.name in old:
            stale = old[dst.name] != digest
        elif _sha256(dst) == digest:
            stale = False
        elif _committed(repo_dir, src, dst):
            stale = False
            kept.append(dst.name)
        else:
            stale = src.stat().st_mtime > dst.stat().st_mtime
        if stale:
            shutil.copy2(src, dst)
            copied.append(dst.name)
        sources[dst.name] = digest
        out[shot_id] = dst
    if sources != old:
        record.write_text(json.dumps(sources, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return out, copied, kept


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _committed(repo_dir: str, *paths: Path) -> bool:
    """True when git tracks every path and none differs from HEAD."""
    names = [str(x.resolve()) for x in paths]
    for args in (["ls-files", "--error-unmatch", "--"], ["diff", "--quiet", "HEAD", "--"]):
        if subprocess.run(["git", "-C", str(repo_dir)] + args + names, capture_output=True).returncode:
            return False
    return True


def _crop_file(key: str) -> str:
    """A crop key's file: `skin-<key>.png`, `<shot>.png`, or `<shot>--<slide>.png` for a slide's own crop."""
    if key.startswith("skin:"):
        return "skin-%s.png" % key[len("skin:"):]
    return "%s.png" % key.replace("@", "--", 1)


def _crop_jobs(data: dict, captures: dict) -> tuple[dict, dict]:
    """(crop key -> (capture key, setting), slide id -> crop key).

    A shot's crop is keyed by its id and takes the first slide's setting that uses it; a later slide
    on the same shot with a different setting gets its own crop, keyed `<shot>@<slide id>` (file
    `<shot>--<slide id>.png`), so two slides can cut one capture differently. Skin captures keep their
    `skin:<key>` crop from `skins.crop`.
    """
    settings = _slide_crops(data)
    jobs = {k: (k, settings.get(k, "auto")) for k in captures}
    slide_keys = {}
    for s in data.get("slides", []):
        shot = s.get("shot")
        if not shot or shot not in captures:
            continue
        setting = s.get("crop", "auto")
        if setting == jobs[shot][1]:
            slide_keys[s.get("id")] = shot
        else:
            key = "%s@%s" % (shot, s.get("id"))
            jobs[key] = (shot, setting)
            slide_keys[s.get("id")] = key
    return jobs, slide_keys


def _slide_crops(data: dict) -> dict:
    """shot id -> crop setting (default "auto"): a shot's from the first slide that uses it, and a
    skin capture's ("skin:<key>") from `skins.crop`, one setting for all or a map skin key -> setting."""
    out = {}
    for s in data.get("slides", []):
        if s.get("shot") and s["shot"] not in out:
            out[s["shot"]] = s.get("crop", "auto")
    sk = data.get("skins") if isinstance(data.get("skins"), dict) else {}
    crop = sk.get("crop")
    for key in (sk.get("shots") or {}):
        setting = crop.get(key, "auto") if isinstance(crop, dict) else crop
        if setting is not None:
            out["skin:" + key] = setting
    return out


def _git(repo_dir: str, *args) -> str:
    r = subprocess.run(["git", "-C", repo_dir, *args], capture_output=True, text=True, timeout=10)
    return r.stdout.strip() if r.returncode == 0 else ""


def _clients(repo_dir: str) -> str:
    roster = repo.roster_path(repo_dir)
    if not roster:
        return ""
    try:
        with open(roster, encoding="utf-8") as f:
            rows = repo.roster_rows(f.read())
    except OSError:
        return ""
    folder = os.path.basename(os.path.realpath(repo_dir)).lower()
    for r in rows:
        if r.folder.lower() == folder:
            return repo.clients_slug(r.clients)
    return ""


def _logo(repo_dir: str) -> Path | None:
    d = Path(repo_dir) / LOGOS_DIR
    if not d.is_dir():
        return None
    files = sorted(f for f in d.iterdir() if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".jpeg"))
    for f in files:
        if f.name.lower().endswith(".logo.png"):
            return f
    pngs = [f for f in files if f.suffix.lower() == ".png"]
    return (pngs or files or [None])[0]


def _skins(repo_dir: str) -> list:
    texts = []
    for rel in SKINDEF_FILES:
        p = Path(repo_dir) / rel
        if p.is_file():
            texts.append(p.read_text(encoding="utf-8"))
    return skindefs.parse_skindefs(texts) if texts else []


def _slug(slide_id: str) -> str:
    s = _LEADING_NN.sub("", slide_id).strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "slide"


def slide_files(data: dict) -> list[tuple[dict, str]]:
    """(slide, file stem `<NN>-<slug>`) in deck order."""
    return [(s, "%02d-%s" % (i + 1, _slug(s.get("id", "")))) for i, s in enumerate(data.get("slides", []))]


def _rel(repo_dir: str, p: Path) -> str:
    return os.path.relpath(str(p), repo_dir).replace(os.sep, "/")


def _file_entry(repo_dir: str, p: Path) -> dict:
    from PIL import Image
    with Image.open(p) as im:
        w, h = im.size
    return {"path": _rel(repo_dir, p), "bytes": p.stat().st_size, "width": w, "height": h}


# ---------------------------------------------------------------- steps

def crop_all(repo_dir: str, data: dict | None = None, save: bool = True, stamp: bool = True) -> dict:
    """Crop every matched capture into captures/crops/, QC each box, and stamp `capture` in showcase.json.

    `stamp=False` (a re-render) keeps an existing stamp, so a copy or target edit does not move
    `capture.commit` past UI commits the captures never saw; a missing stamp is still written.
    """
    from PIL import Image
    try:
        data = data if data is not None else _load(repo_dir)
        raw = _match(repo_dir, data)
    except RenderError as e:
        return {"ok": False, "errors": [str(e)]}
    captures, copied, kept = _clean(repo_dir, data, raw)
    p = _paths(repo_dir)
    p["crops"].mkdir(parents=True, exist_ok=True)
    p["qc"].mkdir(parents=True, exist_ok=True)
    moved = []
    if p["legacy_crops"].is_dir():
        moved = sorted(f.name for f in p["legacy_crops"].iterdir() if f.is_file())
        shutil.rmtree(p["legacy_crops"])
    jobs, slide_keys = _crop_jobs(data, captures)
    _prune_slide_crops(p, {_crop_file(k) for k in jobs})
    report = {}
    qc_flags = []
    for shot_id, (cap_key, setting) in jobs.items():
        src = captures[cap_key]
        with Image.open(src) as im:
            im = im.convert("RGB")
            box = crop.auto_box(im) if setting == "auto" else tuple(setting)
            out = p["crops"] / _crop_file(shot_id)
            crop.apply(im, box).save(out, optimize=True)
            check = crop.qc(im, box)
            sheet = p["qc"] / out.name.replace(".png", "-edges.png")
            crop.edge_sheet(im, box, sheet)
        check["sheet"] = _rel(repo_dir, sheet)
        qc_flags += ["%s: %s" % (shot_id, f) for f in check["flags"]]
        report[shot_id] = {"capture": raw[cap_key].name, "cleaned": _rel(repo_dir, src), "crop": setting, "box": list(box), "file": _rel(repo_dir, out),
                           "qc": check}
    cap = data.get("capture") if isinstance(data.get("capture"), dict) else {}
    if stamp or not (isinstance(cap.get("commit"), str) and cap["commit"].strip()):
        data["capture"] = {"commit": _git(repo_dir, "rev-parse", "HEAD"),
                           "date": datetime.date.today().isoformat()}
        if save:
            spec.save(str(p["json"]), data)
    return {"ok": True, "errors": [], "crops": report, "slideCrops": slide_keys, "qcFlags": qc_flags, "cleanedCopied": copied, "cleanedKept": kept,
            "legacyCropsRemoved": moved, "capture": data["capture"]}


def _prune_slide_crops(p: dict, keep: set) -> None:
    """Remove a slide's own crop (`<shot>--<slide>.png`) and its edge sheet once no slide needs it."""
    for f in sorted(p["crops"].glob("*--*.png")):
        if f.name not in keep:
            f.unlink()
            sheet = p["qc"] / f.name.replace(".png", "-edges.png")
            if sheet.is_file():
                sheet.unlink()


def _backdrop(src: Path, out: Path) -> None:
    from PIL import Image, ImageEnhance, ImageFilter
    with Image.open(src) as im:
        im = im.convert("RGB")
        h = max(1, round(im.size[1] * BACKDROP_W / im.size[0]))
        im = im.resize((BACKDROP_W, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(BACKDROP_BLUR))
        ImageEnhance.Brightness(im).enhance(BACKDROP_DIM).save(out, quality=85)


def _save_jpeg(png: Path, jpg: Path, budget: int = BUDGET) -> int:
    """Write the JPEG at the highest stepped quality that fits `budget`; return the quality used."""
    from PIL import Image
    with Image.open(png) as im:
        im = im.convert("RGB")
        for q in JPEG_QUALITIES:
            im.save(jpg, quality=q, optimize=True, progressive=True)
            if jpg.stat().st_size <= budget:
                return q
    return JPEG_QUALITIES[-1]


def _browser():
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    try:
        return pw, pw.chromium.launch(headless=True)
    except Exception:
        pw.stop()
        raise


def _shoot(browser, html_text: str, tmp: Path, name: str, out: Path, size=(SLIDE_W, SLIDE_H)) -> None:
    page_file = tmp / (name + ".html")
    page_file.write_text(html_text, encoding="utf-8")
    page = browser.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1)
    try:
        page.goto(page_file.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.screenshot(path=str(out), full_page=False)
    finally:
        page.close()


def _contexts(repo_dir: str, data: dict, tmp: Path, captures: dict) -> tuple[dict, list]:
    """(shared SlideContext fields, warnings)."""
    warnings = []
    fonts = Path(repo_dir) / FONTS_DIR
    if not fonts.is_dir():
        warnings.append("no %s: slides fall back to system fonts" % FONTS_DIR)
    logo = _logo(repo_dir)
    if logo is None:
        warnings.append("no logo in %s" % LOGOS_DIR)
    clients = _clients(repo_dir)
    if not clients:
        warnings.append("no roster Clients value for this repo: the title kicker carries no client pill")
    hero = next((s.get("shot") for s in data["slides"] if s.get("layout") == "title" and s.get("shot")), None)
    hero = hero or next((s.get("shot") for s in data["slides"] if s.get("shot")), None)
    backdrop = ""
    if hero and hero in captures:
        bd = tmp / "backdrop.jpg"
        _backdrop(captures[hero], bd)
        backdrop = bd.as_uri()
    addon = data.get("addon", {})
    return {"name": addon.get("name", ""), "tagline": addon.get("tagline", ""),
            "accent": addon.get("accent", "#5aa9ff"), "logo_uri": logo.as_uri() if logo else "",
            "fonts_dir_uri": fonts.as_uri() if fonts.is_dir() else "", "client_pill": clients,
            "backdrop_uri": backdrop}, warnings


def _prune_old(out_dir: Path, keep: set) -> list[str]:
    removed = []
    for f in sorted(out_dir.iterdir()):
        if f.is_file() and _SLIDE_FILE.match(f.name) and f.name not in keep:
            f.unlink()
            removed.append(f.name)
    return removed


def render_all(repo_dir: str) -> dict:
    """Crops, slides (PNG + JPEG), social preview and animations; returns the files and their sizes."""
    _drop_regular(_paths(repo_dir)["out"])
    try:
        data = _load(repo_dir)
    except RenderError as e:
        return {"ok": False, "errors": [str(e)]}
    cropped = crop_all(repo_dir, data, stamp=False)
    if cropped["errors"]:
        return cropped
    p = _paths(repo_dir)
    p["out"].mkdir(parents=True, exist_ok=True)
    captures = _match(repo_dir, data)
    crops = {sid: p["crops"] / _crop_file(sid) for sid in captures}
    shot_uris = {sid: f.as_uri() for sid, f in crops.items() if not sid.startswith("skin:")}
    skin_uris = {sid[len("skin:"):]: f.as_uri() for sid, f in crops.items() if sid.startswith("skin:")}
    slide_keys = cropped.get("slideCrops", {})

    def uris_for(slide):
        """The shot URIs a slide reads, its shot pointed at its own crop when it has one."""
        if slide.get("layout") == "skins":
            return skin_uris
        key = slide_keys.get(slide.get("id"))
        if key and key != slide.get("shot"):
            return dict(shot_uris, **{slide["shot"]: (p["crops"] / _crop_file(key)).as_uri()})
        return shot_uris
    skins = _skins(repo_dir)
    errors, files = [], []
    deck = slide_files(data)
    with tempfile.TemporaryDirectory(prefix="ka0s-showcase-") as td:
        tmp = Path(td)
        base, warnings = _contexts(repo_dir, data, tmp, captures)
        if any(s.get("layout") == "skins" for s, _ in deck) and not skins:
            warnings.append("no skins in %s: the skins slide names none" % " / ".join(SKINDEF_FILES))
        pw, browser = _browser()
        try:
            for i, (slide, stem) in enumerate(deck):
                ctx = slides.SlideContext(index=i + 1, total=len(deck), **base)
                uris = uris_for(slide)
                doc = slides.build_slide_html(slide, uris, ctx, skins)
                png, jpg = p["out"] / (stem + ".png"), p["out"] / (stem + ".jpg")
                _shoot(browser, doc, tmp, stem, png)
                q = _save_jpeg(png, jpg)
                if jpg.stat().st_size > BUDGET:
                    errors.append("%s is %d bytes even at quality %d" % (jpg.name, jpg.stat().st_size, q))
                files.append({"slide": slide.get("id"), "png": _file_entry(repo_dir, png),
                              "jpg": dict(_file_entry(repo_dir, jpg), quality=q)})
            social, social_warn = _social(repo_dir, data, deck, base, skins, uris_for, browser, tmp)
            warnings += social_warn
        finally:
            browser.close()
            pw.stop()
    removed = _prune_old(p["out"], {n for _, s in deck for n in (s + ".png", s + ".jpg")})
    animated = anim_all(repo_dir, data)
    errors += animated["errors"]
    return {"ok": not errors, "errors": errors, "warnings": warnings, "capture": cropped["capture"],
            "crops": cropped["crops"], "qcFlags": cropped.get("qcFlags", []), "slides": files,
            "animations": animated.get("animations", []), "omitted": animated.get("omitted", []),
            "social": social, "removed": removed}


def workers(cpus: int, avail_bytes: int) -> int:
    """Encoder processes: two cores left free, 1 GiB of free memory each, at most `MAX_WORKERS`."""
    return max(1, min(MAX_WORKERS, cpus - 2, avail_bytes // 2**30))


def _available_memory() -> int:
    """MemAvailable from /proc/meminfo in bytes; 4 GiB when that cannot be read."""
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return 4 * 2**30


def _drop_regular(out_dir: Path) -> None:
    for name in ANIM_REGULAR:
        (out_dir / name).unlink(missing_ok=True)


def _encode_deck(deck: list, pngs: dict, work: Path) -> tuple[dict, list]:
    """Encode the animations into `work`; return (file name -> (encoded file, settings), omitted ids).

    A regular file that cannot be fitted is absent from the dict. The hi-res pair is submitted first,
    so it encodes beside the fitting.
    """
    listed = [{"id": s["id"], "layout": s.get("layout")} for s, _ in deck]
    candidates = {}  # (settings, omitted ids) -> the candidate's file
    with ProcessPoolExecutor(workers(os.cpu_count() or 1, _available_memory()),
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        every = [pngs[s["id"]] for s in listed]
        files = {name: (work / name, st) for name, st in zip(ANIM_HIRES, anim.HIRES)}
        hires = [pool.submit(anim.encode, every, out, st) for out, st in files.values()]

        def measure(settings_list, omit):
            keep = [pngs[s["id"]] for s in listed if s["id"] not in omit]
            outs = []
            for st in settings_list:
                candidates[st, tuple(omit)] = out = work / ("%d.%s" % (len(candidates), st.fmt))
                outs.append(out)
            return list(pool.map(anim.encode, itertools.repeat(keep), outs, settings_list))

        webp, gif, omitted = anim.choose(measure, listed)
        for job in hires:
            job.result()
    for name, won in zip(ANIM_REGULAR, (webp, gif)):
        if won:
            files[name] = (candidates[won.settings, tuple(omitted)], won.settings)
    return files, omitted


def _install(files: dict, out_dir: Path) -> None:
    """Move the encoded files into `out_dir`, each through a temporary name there, so none is half-written."""
    staged = {name: out_dir / ("." + name + ".tmp") for name in files}
    try:
        for name, (src, _) in files.items():
            shutil.copyfile(src, staged[name])
        for name, tmp in staged.items():
            os.replace(tmp, out_dir / name)
    finally:
        for tmp in staged.values():
            tmp.unlink(missing_ok=True)


def _animation_entry(repo_dir: str, p: Path, st: anim.Settings) -> dict:
    info = anim.inspect(p)
    return {"path": _rel(repo_dir, p), "bytes": info["bytes"], "width": info["width"],
            "height": info["height"], "frames": info["frames"], "settings": dataclasses.asdict(st)}


def anim_all(repo_dir: str, data: dict | None = None) -> dict:
    """The four animations from the rendered slide PNGs (see the module docstring).

    Both regular files are written or neither: after any failure no earlier one is left behind either.
    """
    p = _paths(repo_dir)
    _drop_regular(p["out"])
    try:
        data = data if data is not None else _load(repo_dir)
    except RenderError as e:
        return {"ok": False, "errors": [str(e)]}
    deck = slide_files(data)
    pngs = {s["id"]: p["out"] / (stem + ".png") for s, stem in deck}
    missing = [_rel(repo_dir, f) for f in pngs.values() if not f.is_file()]
    if missing:
        return {"ok": False, "errors": ["render the slides first; missing: %s" % ", ".join(missing)]}
    try:
        with tempfile.TemporaryDirectory(prefix="ka0s-showcase-anim-") as td:
            files, omitted = _encode_deck(deck, pngs, Path(td))
            errors = ["%s does not fit under %d bytes even with every feature slide left out" % (name, anim.LIMIT)
                      for name in ANIM_REGULAR if name not in files]
            if errors:
                files = {name: files[name] for name in ANIM_HIRES}
            _install(files, p["out"])
        entries = [_animation_entry(repo_dir, p["out"] / name, files[name][1])
                   for name in ANIM_REGULAR + ANIM_HIRES if name in files]
    except Exception as e:  # a worker that raised or was killed: report it, leave nothing to upload
        _drop_regular(p["out"])
        return {"ok": False, "errors": ["cannot build the animations: %s: %s" % (type(e).__name__, e)]}
    return {"ok": not errors, "errors": errors, "animations": entries, "omitted": omitted}


def _social(repo_dir, data, deck, base, skins, uris_for, browser, tmp: Path) -> tuple[dict | None, list]:
    """(the social-preview file entry or None without a title slide, warnings)."""
    from PIL import Image
    title = next(((i, s) for i, (s, _) in enumerate(deck) if s.get("layout") == "title"), None)
    if title is None:
        return None, []
    i, slide = title
    ctx = slides.SlideContext(index=i + 1, total=len(deck), **base)
    doc = slides.build_slide_html(slide, uris_for(slide), ctx, skins)
    doc = doc.replace("</style>", _SOCIAL_CSS + "\n</style>", 1)
    raw = tmp / "social-raw.png"
    _shoot(browser, doc, tmp, "social", raw, size=(SLIDE_W, SLIDE_W // 2))
    out = _paths(repo_dir)["out"] / "social-preview.png"
    with Image.open(raw) as im:
        card = im.convert("RGB").resize((SOCIAL_W, SOCIAL_H), Image.LANCZOS)
        card.save(out, optimize=True)
        if out.stat().st_size > SOCIAL_BUDGET:
            card.quantize(colors=256, method=Image.Quantize.MEDIANCUT).save(out, optimize=True)
    warnings = []
    if out.stat().st_size > SOCIAL_BUDGET:
        warnings.append("social-preview.png is %d bytes, over GitHub's 1 MB social preview limit"
                        % out.stat().st_size)
    return _file_entry(repo_dir, out), warnings


def social_all(repo_dir: str) -> dict:
    """social-preview.png alone (crops must exist: run `crop` or `render` first)."""
    try:
        data = _load(repo_dir)
        captures = _match(repo_dir, data)
    except RenderError as e:
        return {"ok": False, "errors": [str(e)]}
    p = _paths(repo_dir)
    crops = {sid: p["crops"] / _crop_file(sid) for sid in captures if not sid.startswith("skin:")}
    missing = [_rel(repo_dir, f) for f in crops.values() if not f.is_file()]
    if missing:
        return {"ok": False, "errors": ["crop first; missing: %s" % ", ".join(missing)]}
    p["out"].mkdir(parents=True, exist_ok=True)
    deck = slide_files(data)
    with tempfile.TemporaryDirectory(prefix="ka0s-showcase-") as td:
        tmp = Path(td)
        base, warnings = _contexts(repo_dir, data, tmp, captures)
        pw, browser = _browser()
        try:
            # The title slide comes first, so it always reads its shot's own crop.
            uris = {sid: f.as_uri() for sid, f in crops.items()}
            social, social_warn = _social(repo_dir, data, deck, base, _skins(repo_dir),
                                          lambda _slide: uris, browser, tmp)
            warnings += social_warn
        finally:
            browser.close()
            pw.stop()
    if social is None:
        return {"ok": False, "errors": ["the deck has no title slide"]}
    return {"ok": True, "errors": [], "warnings": warnings, "social": social}
