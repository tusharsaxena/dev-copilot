#!/usr/bin/env python3
"""Tests for scripts/showcase/anim.py. Run: python3 scripts/test_showcase_anim.py

The fitting tests are stdlib. The encoding tests need Pillow, so they run only under the render
venv's Python (~/.claude/dev-copilot/showcase/venv/bin/python) and skip elsewhere.
"""

import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase import anim  # noqa: E402

DECK = [{"id": "01-title", "layout": "title"}, {"id": "02-a", "layout": "callouts"},
        {"id": "03-b", "layout": "strip"}, {"id": "04-c", "layout": "callouts"},
        {"id": "05-skins", "layout": "skins"}]


GREEN = (0, 255, 0)
BLOCK = (200, 200, 499, 499)  # the green block on every fixture slide
BACKGROUNDS = ((40, 30, 80), (110, 45, 30), (25, 80, 95))


def pillow_available() -> bool:
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False
    return True


def draw_slide(path, index):
    """A 1920x1080 PNG: a shaded background (many colors, as a real slide has), green and text."""
    from PIL import Image, ImageDraw, ImageFont
    ramp = Image.linear_gradient("L").resize((1920, 1080))
    shades = [ramp.point(lambda v, c=c: (c + v // 3) % 256) for c in BACKGROUNDS[index]]
    shades[1] = shades[1].transpose(Image.Transpose.ROTATE_180)
    im = Image.merge("RGB", shades)
    d = ImageDraw.Draw(im)
    d.rectangle(BLOCK, fill=GREEN)
    d.text((700, 500), "Slide %d" % (index + 1), font=ImageFont.load_default(size=120), fill=(255, 255, 255))
    im.save(path)
    return path


def frames_of(path):
    """Every decoded frame of an animation, as RGB images."""
    from PIL import Image
    out = []
    with Image.open(path) as im:
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            out.append(im.convert("RGB"))
    return out


def fake(size, error=lambda st: 1.0, seen=None):
    """A `measure` whose bytes and error come from formulas; `seen` collects (settings, omit)."""
    def measure(settings_list, omit):
        if seen is not None:
            seen.extend((st, tuple(omit)) for st in settings_list)
        return [anim.Measured(st, size(st), error(st)) for st in settings_list]
    return measure


class Fitting(unittest.TestCase):
    def test_limit_is_strict(self):
        self.assertTrue(anim.fits(1_999_999))
        self.assertFalse(anim.fits(2_000_000))

    def test_webp_takes_the_highest_quality_that_fits(self):
        got = anim.best_webp(fake(lambda st: 1_000_000 + 10_310 * st.quality), [])
        self.assertEqual((got.settings.quality, got.settings.width), (96, 1920))

    def test_webp_perfect_deck_uses_quality_100(self):
        got = anim.best_webp(fake(lambda st: 900_000), [])
        self.assertEqual(got.settings.quality, 100)

    def test_webp_narrows_only_after_quality_75(self):
        got = anim.best_webp(fake(lambda st: 2_100_000 * st.width // 1920), [])
        self.assertEqual((got.settings.width, got.settings.quality), (1792, 75))

    def test_webp_none_below_1280(self):
        seen = []
        self.assertIsNone(anim.best_webp(fake(lambda st: 3_000_000, seen=seen), []))
        self.assertEqual(min(st.width for st, _ in seen), 1280)

    def test_gif_takes_the_lowest_error_that_fits(self):
        # (width, colors): (bytes, error). Everything else is over the limit with a high error.
        table = {(1920, 128): (1_900_000, 30.0), (1600, 256): (1_800_000, 10.0),
                 (1280, 192): (1_500_000, 20.0), (1856, 256): (2_000_000, 1.0)}

        def look(st, i, other):
            return table.get((st.width, st.colors), (3_000_000, other))[i]

        got = anim.best_gif(fake(lambda st: look(st, 0, 90.0), lambda st: look(st, 1, 90.0)), [])
        self.assertEqual((got.settings.width, got.settings.colors), (1600, 256))

    def test_gif_ties_go_to_the_wider_file(self):
        got = anim.best_gif(fake(lambda st: 1_000_000 if st.width <= 1472 else 3_000_000), [])
        self.assertEqual(got.settings.width, 1472)

    def test_both_formats_omit_the_same_slides(self):
        seen = []

        def measure(settings_list, omit):
            seen.extend((st.fmt, tuple(omit)) for st in settings_list)
            return [anim.Measured(st, 1_000_000 if st.fmt == "webp" or "04-c" in omit else 3_000_000,
                                  float(len(omit))) for st in settings_list]

        webp, gif, omitted = anim.choose(measure, DECK)
        self.assertEqual(omitted, ["04-c"])
        # `error` carries the length of the omit list each result was measured with.
        self.assertEqual((webp.error, gif.error), (1.0, 1.0))
        self.assertEqual((webp.settings.fmt, gif.settings.fmt), ("webp", "gif"))
        self.assertEqual({o for f, o in seen if f == "webp"}, {(), ("04-c",)})
        self.assertEqual({o for f, o in seen if f == "gif"}, {(), ("04-c",)})

    def test_title_and_skins_are_never_omitted(self):
        self.assertEqual(anim.choose(fake(lambda st: 5_000_000), DECK),
                         (None, None, ["04-c", "03-b", "02-a"]))


@unittest.skipUnless(pillow_available(), "needs Pillow (run under the render venv's Python)")
class Encoding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        cls.slides = [draw_slide(cls.tmp / ("%d.png" % i), i) for i in range(3)]

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def build(self, st, slides=None):
        out = self.tmp / "out" / ("deck." + st.fmt)
        return out, anim.encode(slides or self.slides, out, st)

    def test_four_kinds(self):
        kinds = (anim.Settings("webp", 1920, quality=90), anim.Settings("gif", 1152, colors=256)) + anim.HIRES
        for st in kinds:
            with self.subTest(st=st):
                out, got = self.build(st)
                info = anim.inspect(out)
                self.assertEqual(info, {"format": st.fmt.upper(), "width": st.width,
                                        "height": st.width * 9 // 16, "frames": 3, "totalMs": 8400,
                                        "loop": 0, "bytes": out.stat().st_size})
                self.assertEqual((got.settings, got.bytes), (st, info["bytes"]))

    def test_hires_webp_is_pixel_exact(self):
        from PIL import Image
        out, got = self.build(anim.HIRES[0])
        for frame, slide in zip(frames_of(out), self.slides, strict=True):
            with Image.open(slide) as im:
                self.assertEqual(frame.tobytes(), im.convert("RGB").tobytes())
        self.assertEqual(got.error, 0.0)

    def test_gif_keeps_vivid_green(self):
        out, _ = self.build(anim.Settings("gif", 1152, colors=256))
        centre = ((BLOCK[0] + BLOCK[2]) * 1152 // 3840, (BLOCK[1] + BLOCK[3]) * 1152 // 3840)
        for frame in frames_of(out):
            got = frame.getpixel(centre)
            self.assertTrue(all(abs(a - b) <= 40 for a, b in zip(got, GREEN)), got)

    def test_identical_neighbours_keep_their_time(self):
        a, b = self.slides[0], self.slides[1]
        for st in (anim.Settings("webp", 1920, quality=90), anim.Settings("gif", 1152, colors=256)):
            with self.subTest(st=st):
                out, got = self.build(st, [a, a, b])
                info = anim.inspect(out)
                self.assertEqual((info["frames"], info["totalMs"]), (2, 8400))
                # The merged frame still stands for both A slides when the error is measured.
                self.assertLess(got.error, 100.0)

    def test_one_slide(self):
        for st in (anim.Settings("webp", 1920, quality=90), anim.Settings("gif", 1152, colors=256)) + anim.HIRES:
            with self.subTest(st=st):
                out, _ = self.build(st, self.slides[:1])
                self.assertEqual(anim.inspect(out)["frames"], 1)

    def test_still_image(self):
        from PIL import Image
        still = self.tmp / "still.webp"
        Image.new("RGB", (64, 36), GREEN).save(still)
        info = anim.inspect(still)
        self.assertEqual((info["frames"], info["totalMs"]), (1, 0))


if __name__ == "__main__":
    unittest.main()
