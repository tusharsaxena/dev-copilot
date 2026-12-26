#!/usr/bin/env python3
"""Tests for scripts/showcase/crop.py and render.py. Run: python3 scripts/test_showcase_render.py

The worker-count tests are stdlib. The rest need Pillow (the deck render also Playwright), so they run
only under the render venv's Python (~/.claude/dev-copilot/showcase/venv/bin/python) and skip elsewhere.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase import anim, render  # noqa: E402
from test_showcase_anim import draw_slide  # noqa: E402
from test_showcase_layout import SKINDEFS, SKINDEFS_OTHERS  # noqa: E402

MB19 = 1_900_000


def venv_available() -> bool:
    try:
        import PIL  # noqa: F401
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


def pillow_available() -> bool:
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False
    return True


class Workers(unittest.TestCase):
    def test_workers_follow_cores_and_memory(self):
        self.assertEqual(render.workers(16, 30 * 2**30), 12)
        self.assertEqual(render.workers(16, 3 * 2**30), 3)
        self.assertEqual(render.workers(1, 2**29), 1)


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class AutoCrop(unittest.TestCase):
    def test_auto_box_finds_a_narrow_window(self):
        from PIL import Image, ImageDraw
        from showcase import crop
        im = Image.new("RGB", (1600, 900), (40, 70, 40))
        d = ImageDraw.Draw(im)
        for x in range(0, 1600, 7):  # world texture: short, scattered steps
            d.line((x, (x * 13) % 900, x + 3, (x * 13) % 900 + 3), fill=(90, 120, 60))
        d.rectangle((500, 200, 899, 699), fill=(20, 20, 26), outline=(200, 200, 210), width=2)
        self.assertEqual(crop.auto_box(im), (500, 200, 400, 500))

    def test_auto_box_without_a_window_keeps_everything(self):
        from PIL import Image
        from showcase import crop
        self.assertEqual(crop.auto_box(Image.new("RGB", (640, 360), (10, 20, 30))), (0, 0, 640, 360))


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class CropQC(unittest.TestCase):
    # red under: a crop one pixel loose, a box holding two docked windows, and a skin with no
    # outline all passed the eye on downscaled previews (DropWatcher's showcase, 2026-12-12)

    @staticmethod
    def scene(windows):
        """A noisy world with outlined windows: each (x, y, w, h), a 1-px gray outline."""
        import random
        from PIL import Image, ImageDraw
        rnd = random.Random(7)
        im = Image.new("RGB", (800, 600))
        im.putdata([(rnd.randrange(60, 200), rnd.randrange(60, 200), rnd.randrange(60, 200))
                    for _ in range(800 * 600)])
        d = ImageDraw.Draw(im)
        for x, y, w, h in windows:
            d.rectangle((x, y, x + w - 1, y + h - 1), fill=(26, 26, 26), outline=(51, 51, 51))
        return im

    def test_tight_box_passes(self):
        from showcase import crop
        im = self.scene([(100, 80, 400, 300)])
        r = crop.qc(im, (100, 80, 400, 300))
        self.assertTrue(r["ok"], r["flags"])

    def test_loose_and_clipping_sides(self):
        from showcase import crop
        im = self.scene([(100, 80, 400, 300)])
        r = crop.qc(im, (99, 79, 402, 302))          # one px of world on every side
        self.assertEqual({e["verdict"] for e in r["edges"].values()}, {"loose"})
        self.assertEqual(r["edges"]["top"]["offset"], 1)
        r = crop.qc(im, (100, 83, 400, 297))         # top cut 3 px into the window
        self.assertEqual(r["edges"]["top"]["verdict"], "clips")
        self.assertFalse(r["ok"])

    def test_two_docked_windows_flag_an_inner_border(self):
        from showcase import crop
        im = self.scene([(100, 80, 300, 200), (400, 80, 150, 200)])
        r = crop.qc(im, (100, 80, 450, 200))          # both windows in one box
        self.assertTrue(any(f["axis"] == "x" for f in r["innerBorders"]), r)
        r = crop.qc(im, (400, 80, 150, 200))          # the docked panel alone: shared border is fine
        self.assertEqual(r["edges"]["left"]["verdict"], "ok", r)
        self.assertEqual(r["innerBorders"], [])

    def test_edge_sheet_is_written(self):
        from PIL import Image
        from showcase import crop
        im = self.scene([(100, 80, 400, 300)])
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "edges.png")
            crop.edge_sheet(im, (100, 80, 400, 300), out)
            with Image.open(out) as sheet:
                self.assertGreater(sheet.size[0], 800)


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class SkinsCrop(unittest.TestCase):
    def test_skins_crop_cuts_skin_captures(self):
        # red under: skin captures named no slide, so crop_all always auto-cropped them and a busy
        # full-screen capture kept the whole screen (DropWatcher's showcase, 2026-12-12)
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            fixture_repo(d)
            p = os.path.join(d, "media", "screenshots", "showcase.json")
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            data["skins"]["crop"] = {"ka0s": [100, 50, 400, 300]}
            report = render.crop_all(d, data, save=False)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["crops"]["skin:ka0s"]["box"], [100, 50, 400, 300])
            self.assertEqual(report["crops"]["skin:obsidian"]["crop"], "auto")
            out = os.path.join(d, "media", "screenshots", "captures", "crops")
            with Image.open(os.path.join(out, "skin-ka0s.png")) as im:
                self.assertEqual(im.size, (400, 300))
            # the raw captures are read-only: cropping never rewrites, moves or deletes one
            raw = os.path.join(d, "media", "screenshots", "captures", "raw")
            def snapshot():
                return {n: Path(raw, n).read_bytes() for n in os.listdir(raw)}
            before = snapshot()
            report = render.crop_all(d, data, save=False)
            self.assertEqual(snapshot(), before)
            # crop reads working copies in cleaned/, named for their shot ("02-Window.PNG" -> 02-window.png)
            cleaned = os.path.join(d, "media", "screenshots", "captures", "cleaned")
            self.assertTrue(os.path.isfile(os.path.join(cleaned, "02-window.png")), os.listdir(cleaned))
            self.assertEqual(report["crops"]["02-window"]["capture"], "02-Window.PNG")
            # a fix made in cleaned/ survives a re-crop while its raw capture is unchanged
            with Image.open(os.path.join(cleaned, "skin-ka0s.png")) as im:
                im.convert("RGB").resize((500, 400)).save(os.path.join(cleaned, "skin-ka0s.png"))
            report = render.crop_all(d, data, save=False)
            self.assertNotIn("skin-ka0s.png", report["cleanedCopied"])
            data["skins"]["crop"] = [10, 10, 200, 100]   # one box for every skin
            report = render.crop_all(d, data, save=False)
            self.assertEqual(report["crops"]["skin:obsidian"]["box"], [10, 10, 200, 100])


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class CleanedCopies(unittest.TestCase):
    """red under: a cleaned copy was replaced whenever its raw capture had a newer mtime, and a git
    checkout sets mtimes in any order (PartyFrameEnhanced lost its fixed captures, 2026-12-27)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name
        fixture_repo(self.d)
        with open(os.path.join(self.d, "media", "screenshots", "showcase.json"), encoding="utf-8") as f:
            self.data = json.load(f)
        caps = Path(self.d, "media", "screenshots", "captures")
        self.raw, self.cleaned = caps / "raw" / "02-Window.PNG", caps / "cleaned" / "02-window.png"
        self.sources = caps / "cleaned" / "sources.json"
        self.crop()

    def crop(self):
        report = render.crop_all(self.d, self.data, save=False)
        self.assertTrue(report["ok"], report)
        return report

    def fix(self):
        from PIL import Image
        with Image.open(self.cleaned) as im:
            fixed = im.convert("RGB")
        fixed.putpixel((3, 3), (1, 2, 3))
        fixed.save(self.cleaned)
        return self.cleaned.read_bytes()

    def raw_is_newer(self):
        os.utime(self.cleaned, (1000, 1000))
        os.utime(self.raw, (9000, 9000))

    def test_a_newer_mtime_alone_keeps_the_fix(self):
        fixed = self.fix()
        self.raw_is_newer()
        self.assertNotIn("02-window.png", self.crop()["cleanedCopied"])
        self.assertEqual(self.cleaned.read_bytes(), fixed)

    def test_a_retaken_capture_is_copied_whatever_its_mtime(self):
        from PIL import Image
        self.fix()
        with Image.open(self.raw) as im:
            retaken = im.convert("RGB")
        retaken.putpixel((5, 5), (9, 8, 7))
        retaken.save(self.raw)
        os.utime(self.raw, (1000, 1000))
        self.assertIn("02-window.png", self.crop()["cleanedCopied"])
        self.assertEqual(self.cleaned.read_bytes(), self.raw.read_bytes())

    def test_an_older_showcase_keeps_its_committed_fix_and_says_so(self):
        # no sources.json yet: both files committed and unchanged means the difference is a fix
        fixed = self.fix()
        self.sources.unlink()
        for args in (["init", "-q"], ["add", "-A"],
                     ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "t"]):
            subprocess.run(["git", "-C", self.d] + args, check=True, capture_output=True)
        self.raw_is_newer()
        report = self.crop()
        self.assertNotIn("02-window.png", report["cleanedCopied"])
        self.assertEqual(report["cleanedKept"], ["02-window.png"])
        self.assertEqual(self.cleaned.read_bytes(), fixed)
        self.assertEqual(self.crop()["cleanedKept"], [])   # recorded now

    def test_an_older_showcase_takes_an_uncommitted_newer_capture(self):
        self.fix()
        self.sources.unlink()
        self.raw_is_newer()
        self.assertIn("02-window.png", self.crop()["cleanedCopied"])


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class SlideCrop(unittest.TestCase):
    def test_two_slides_crop_one_capture_differently(self):
        # red under: crops were keyed by shot, so the first slide's crop won and a second slide on the
        # same capture with its own box got the first slide's (ItemSearch's showcase, 2026-12-12)
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            fixture_repo(d)
            p = os.path.join(d, "media", "screenshots", "showcase.json")
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            data["slides"][1]["crop"] = [600, 200, 700, 700]
            detail = {"id": "03-detail", "layout": "callouts", "shot": "02-window", "kicker": "DETAIL",
                      "headline": ["One corner,", "up close"], "body": "A second crop.",
                      "crop": [700, 300, 200, 100],
                      "callouts": [{"title": "Corner", "text": "c", "target": [0.5, 0.5]}]}
            same = dict(detail, id="04-same", crop=[600, 200, 700, 700])
            data["slides"][2:2] = [detail, same]
            report = render.crop_all(d, data, save=False)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["crops"]["02-window"]["box"], [600, 200, 700, 700])
            self.assertEqual(report["crops"]["02-window@03-detail"]["box"], [700, 300, 200, 100])
            self.assertNotIn("02-window@04-same", report["crops"])     # the same box shares the crop
            self.assertEqual(report["slideCrops"], {"01-title": "01-hero", "02-window": "02-window",
                                                    "03-detail": "02-window@03-detail", "04-same": "02-window"})
            out = os.path.join(d, "media", "screenshots", "captures", "crops")
            with Image.open(os.path.join(out, "02-window--03-detail.png")) as im:
                self.assertEqual(im.size, (200, 100))
            self.assertTrue(os.path.isfile(os.path.join(out, "qc", "02-window--03-detail-edges.png")))
            # a slide that no longer needs its own crop leaves no stale file behind
            data["slides"] = [s for s in data["slides"] if s["id"] != "03-detail"]
            report = render.crop_all(d, data, save=False)
            self.assertFalse(os.path.exists(os.path.join(out, "02-window--03-detail.png")))
            self.assertFalse(os.path.exists(os.path.join(out, "qc", "02-window--03-detail-edges.png")))


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True)


def fixture_repo(d):
    """A repo with a 3-slide deck (title, callouts, skins), solid-color captures and two skins."""
    from PIL import Image, ImageDraw
    os.makedirs(os.path.join(d, "media", "screenshots", "captures", "raw"))
    os.makedirs(os.path.join(d, "libs", "LibKa0s"))
    for name, text in (("SkinDefs.lua", SKINDEFS), ("SkinDefsOthers.lua", SKINDEFS_OTHERS)):
        with open(os.path.join(d, "libs", "LibKa0s", name), "w", encoding="utf-8") as f:
            f.write(text)
    cap = os.path.join(d, "media", "screenshots", "captures", "raw")
    Image.new("RGB", (1920, 1080), (60, 90, 140)).save(os.path.join(cap, "01-hero.png"))
    framed = Image.new("RGB", (1920, 1080), (30, 60, 30))
    ImageDraw.Draw(framed).rectangle((600, 200, 1299, 899), fill=(18, 18, 24), outline=(220, 220, 230), width=3)
    framed.save(os.path.join(cap, "02-Window.PNG"))
    Image.new("RGB", (900, 600), (20, 20, 20)).save(os.path.join(cap, "skin-ka0s.png"))
    Image.new("RGB", (900, 600), (5, 5, 30)).save(os.path.join(cap, "skin-obsidian.png"))
    data = {
        "schemaVersion": 1,
        "addon": {"name": "Ka0s Test Addon", "tagline": "A fixture deck", "accent": "#5aa9ff"},
        "capture": {"commit": "", "date": ""},
        "shots": [{"id": "01-hero", "file": "01-hero.png"}, {"id": "02-window", "file": "02-window.png"}],
        "slides": [
            {"id": "01-title", "layout": "title", "shot": "01-hero",
             "headline": ["Everything at", "a glance"], "body": "A fixture."},
            {"id": "02-window", "layout": "callouts", "shot": "02-window", "kicker": "THE WINDOW",
             "headline": ["One window,", "every answer"], "body": "Cards point at things.",
             "callouts": [{"title": "Top", "text": "a", "target": [0.5, 0.1]},
                          {"title": "Bottom", "text": "b", "target": [0.5, 0.9]}]},
            {"id": "03-skins", "layout": "skins", "headline": ["Two skins,", "one click"]},
        ],
        "skins": {"surface": "the window", "shots": {"ka0s": "skin-ka0s.png", "obsidian": "skin-obsidian.png"}},
    }
    with open(os.path.join(d, "media", "screenshots", "showcase.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    git(d, "init", "-q", "-b", "master")
    git(d, "config", "user.email", "t@example.com")
    git(d, "config", "user.name", "T")
    git(d, "add", "media/screenshots/showcase.json")
    git(d, "commit", "-q", "-m", "fixture")


REGULAR = ("showcase.webp", "showcase.gif")
HIRES = ("showcase-hires.webp", "showcase-hires.gif")
SLIDE_PNGS = ("01-title.png", "02-window.png", "03-skins.png")


def die(*_args):
    """Stands in for anim.encode in a worker that is killed outright."""
    os._exit(1)


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class AnimAll(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = tmp.name
        fixture_repo(self.repo)
        self.out = Path(self.repo, "media", "screenshots", "showcase")
        self.out.mkdir()
        for i, name in enumerate(SLIDE_PNGS):
            draw_slide(self.out / name, i)

    def old_deck(self):
        """The regular pair an earlier, good build left behind."""
        for name in REGULAR:
            (self.out / name).write_bytes(b"old")

    def left(self):
        return sorted(os.listdir(self.out))

    def assert_failed_clean(self, report):
        self.assertFalse(report["ok"], report)
        self.assertTrue(report["errors"])
        self.assertEqual(self.left(), list(SLIDE_PNGS))

    def test_failed_fit_leaves_no_regular_file(self):
        self.old_deck()
        with mock.patch.object(anim, "LIMIT", 10):
            report = render.anim_all(self.repo)
        self.assertFalse(report["ok"], report)
        for name in REGULAR:
            self.assertTrue(any(name in e for e in report["errors"]), report["errors"])
        # The hi-res pair has no limit, so it is still written; nothing else is.
        self.assertEqual(self.left(), sorted(SLIDE_PNGS + HIRES))

    def test_one_format_not_fitting_writes_neither(self):
        def choose(measure, slides):
            webp, = measure([anim.Settings("webp", 1920, quality=80)], [])
            return webp, None, []

        self.old_deck()
        with mock.patch.object(anim, "choose", choose):
            report = render.anim_all(self.repo)
        self.assertFalse(report["ok"], report)
        self.assertEqual(len(report["errors"]), 1, report["errors"])
        self.assertIn("showcase.gif", report["errors"][0])
        self.assertEqual(self.left(), sorted(SLIDE_PNGS + HIRES))

    def test_hires_keeps_the_slides_the_regular_pair_leaves_out(self):
        def choose(measure, slides):
            omit = ["02-window"]
            webp, gif = measure([anim.Settings("webp", 1920, quality=80),
                                 anim.Settings("gif", 960, colors=128)], omit)
            return webp, gif, omit

        with mock.patch.object(anim, "choose", choose):
            report = render.anim_all(self.repo)
        self.assertEqual(report["errors"], [], report)
        self.assertEqual(report["omitted"], ["02-window"])
        self.assertEqual([(Path(e["path"]).name, e["width"], e["height"], e["frames"]) for e in report["animations"]],
                         [("showcase.webp", 1920, 1080, 2), ("showcase.gif", 960, 540, 2),
                          ("showcase-hires.webp", 1920, 1080, 3), ("showcase-hires.gif", 1920, 1080, 3)])
        for entry in report["animations"]:
            self.assertEqual(entry["bytes"], Path(self.repo, entry["path"]).stat().st_size)
        self.assertEqual(report["animations"][1]["settings"],
                         {"fmt": "gif", "width": 960, "quality": 0, "colors": 128, "lossless": False})
        self.assertEqual(self.left(), sorted(SLIDE_PNGS + REGULAR + HIRES))

    def test_worker_crash_is_an_error(self):
        self.old_deck()
        png = self.out / "02-window.png"
        png.write_bytes(png.read_bytes()[:20])
        self.assert_failed_clean(render.anim_all(self.repo))

    def test_killed_worker_is_an_error(self):
        self.old_deck()
        with mock.patch.object(anim, "encode", die):
            self.assert_failed_clean(render.anim_all(self.repo))

    def test_missing_slides(self):
        self.old_deck()
        (self.out / "02-window.png").unlink()
        report = render.anim_all(self.repo)
        self.assertFalse(report["ok"])
        self.assertIn("render the slides first", report["errors"][0])
        self.assertIn("02-window.png", report["errors"][0])
        self.assertEqual(self.left(), ["01-title.png", "03-skins.png"])

    def test_failed_render_leaves_no_old_regular_file(self):
        self.old_deck()
        os.remove(os.path.join(self.repo, "media", "screenshots", "captures", "raw", "01-hero.png"))
        report = render.render_all(self.repo)
        self.assertTrue(report["errors"], report)
        self.assertEqual(self.left(), list(SLIDE_PNGS))


@unittest.skipUnless(venv_available(), "needs Pillow and Playwright (run under the render venv's Python)")
class RenderDeck(unittest.TestCase):
    def test_render_fixture_deck(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            fixture_repo(d)
            report = render.render_all(d)
            self.assertEqual(report["errors"], [], report)
            out = os.path.join(d, "media", "screenshots", "showcase")
            for stem in ("01-title", "02-window", "03-skins"):
                with Image.open(os.path.join(out, stem + ".png")) as im:
                    self.assertEqual(im.size, (1920, 1080))
                jpg = os.path.join(out, stem + ".jpg")
                self.assertLessEqual(os.path.getsize(jpg), MB19)
            for name in REGULAR:
                self.assertLess(os.path.getsize(os.path.join(out, name)), 2_000_000, name)
            for name in REGULAR + HIRES:
                info = anim.inspect(os.path.join(out, name))
                self.assertEqual(info["totalMs"], 8400, name)
                if name != "showcase.gif":
                    self.assertEqual((info["width"], info["height"]), (1920, 1080), name)
            self.assertEqual(report["omitted"], [])
            self.assertEqual([e["path"].rsplit("/", 1)[1] for e in report["animations"]], list(REGULAR + HIRES))
            with Image.open(os.path.join(out, "social-preview.png")) as im:
                self.assertEqual(im.size, (1280, 640))
            # The framed capture is cut to its window; the crops and the capture stamp are recorded.
            self.assertEqual(report["crops"]["02-window"]["box"], [600, 200, 700, 700])
            for name in ("01-hero.png", "02-window.png", "skin-ka0s.png", "skin-obsidian.png"):
                self.assertTrue(os.path.isfile(os.path.join(d, "media", "screenshots", "captures", "crops", name)), name)
            with open(os.path.join(d, "media", "screenshots", "showcase.json"), encoding="utf-8") as f:
                stamped = json.load(f)
            head = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            self.assertEqual(stamped["capture"]["commit"], head)
            self.assertRegex(stamped["capture"]["date"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertLessEqual(os.path.getsize(os.path.join(out, "social-preview.png")), render.SOCIAL_BUDGET)
            # A stale slide from a longer earlier deck is removed on re-render, and the re-render keeps
            # the capture stamp even after a new commit: only an explicit crop moves it.
            git(d, "commit", "-q", "--allow-empty", "-m", "ui change")
            stale = os.path.join(out, "04-old.jpg")
            open(stale, "wb").close()
            report = render.render_all(d)
            self.assertEqual(report["errors"], [], report)
            self.assertFalse(os.path.exists(stale))
            self.assertIn("04-old.jpg", report["removed"])
            self.assertEqual(report["capture"]["commit"], head)
            with open(os.path.join(d, "media", "screenshots", "showcase.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["capture"]["commit"], head)
            cropped = render.crop_all(d)
            self.assertNotEqual(cropped["capture"]["commit"], head)


if __name__ == "__main__":
    unittest.main()
