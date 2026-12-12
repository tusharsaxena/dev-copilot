#!/usr/bin/env python3
"""Tests for scripts/showcase/gif.py, crop.py and render.py. Run: python3 scripts/test_showcase_render.py

The ladder and size-fitting tests are stdlib. The rest need Pillow and Playwright, so they run only
under the render venv's Python (~/.claude/dev-copilot/showcase/venv/bin/python) and skip elsewhere.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase import gif  # noqa: E402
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


class Ladder(unittest.TestCase):
    def test_ladder_order(self):
        steps = gif.ladder()
        self.assertEqual([(s["frames"], s["colors"], s["width"]) for s in steps],
                         [(8, 128, 960), (6, 128, 960), (4, 128, 960), (4, 96, 960), (4, 96, 854)])
        self.assertEqual(steps[0]["height"], 540)
        self.assertEqual(steps[-1]["height"], 480)

    def test_choose_first_fitting_step(self):
        sizes = {8: 2_400_000, 6: 1_950_000, 4: 1_800_000}
        settings, omitted = gif.choose(lambda st: sizes[st["frames"]])
        self.assertEqual((settings["frames"], settings["colors"], settings["width"]), (4, 128, 960))
        self.assertTrue(settings["fits"])
        self.assertEqual(omitted, [])

    def test_choose_drops_feature_slides_last(self):
        deck = [{"id": "01-title", "layout": "title"}, {"id": "02-a", "layout": "callouts"},
                {"id": "03-b", "layout": "strip"}, {"id": "04-c", "layout": "callouts"},
                {"id": "05-skins", "layout": "skins"}]
        seen = []

        def size(st):
            seen.append((st["frames"], st["colors"], st["width"], tuple(st["omit"])))
            # 0.6 MB per slide kept: five slides never fit; three do.
            return 600_000 * (5 - len(st["omit"]))

        settings, omitted = gif.choose(size, MB19, deck)
        # The whole ladder is tried first, every slide kept.
        self.assertEqual([s[:3] for s in seen[:5]], [(s["frames"], s["colors"], s["width"]) for s in gif.ladder()])
        self.assertTrue(all(s[3] == () for s in seen[:5]))
        # Then feature slides go from the end of the deck; title and skins stay.
        self.assertEqual(omitted, ["04-c", "03-b"])
        self.assertTrue(settings["fits"])
        self.assertEqual((settings["frames"], settings["colors"], settings["width"]), (4, 96, 854))

    def test_choose_reports_no_fit(self):
        deck = [{"id": "01-title", "layout": "title"}, {"id": "02-a", "layout": "callouts"},
                {"id": "03-skins", "layout": "skins"}]
        settings, omitted = gif.choose(lambda st: 5_000_000, MB19, deck)
        self.assertFalse(settings["fits"])
        self.assertEqual(omitted, ["02-a"])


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
        from showcase import render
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
class SlideCrop(unittest.TestCase):
    def test_two_slides_crop_one_capture_differently(self):
        # red under: crops were keyed by shot, so the first slide's crop won and a second slide on the
        # same capture with its own box got the first slide's (ItemSearch's showcase, 2026-12-12)
        from PIL import Image
        from showcase import render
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


@unittest.skipUnless(venv_available(), "needs Pillow and Playwright (run under the render venv's Python)")
class RenderDeck(unittest.TestCase):
    def test_render_fixture_deck(self):
        from PIL import Image
        from showcase import render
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
            gif_path = os.path.join(out, "showcase.gif")
            self.assertLessEqual(os.path.getsize(gif_path), MB19)
            with Image.open(gif_path) as im:
                self.assertEqual(im.size, (960, 540))
                self.assertGreater(getattr(im, "n_frames", 1), 3)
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
