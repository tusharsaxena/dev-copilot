#!/usr/bin/env python3
"""Tests for scripts/showcase/slides.py (stdlib only; no browser).

Run: python3 scripts/test_showcase_slides.py
"""

import os
import re
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase.skindefs import Skin  # noqa: E402
from showcase.slides import SlideContext, build_slide_html, client_pill_text, image_size  # noqa: E402

SKIN_KEYS = ["ka0s", "obsidian", "azeroth", "glass", "contrast", "ember", "wow", "midnight", "forever"]


def _png(path, w, h):
    """A minimal valid w x h grey PNG."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\x80" * w for _ in range(h))
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    Path(path).write_bytes(data)


def _ctx(**kw):
    base = dict(name="Aura Master", tagline="Your buffs and debuffs, your way", accent="#5aa9ff",
                logo_uri="file:///tmp/logo.png", fonts_dir_uri="file:///tmp/fonts",
                client_pill="retail+forever", index=1, total=5, backdrop_uri="file:///tmp/bg.jpg")
    base.update(kw)
    return SlideContext(**base)


def _text(html_doc):
    """Visible text: the body with tags removed and whitespace collapsed."""
    body = html_doc.split("<body", 1)[1]
    body = re.sub(r"<script.*?</script>", " ", body, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))


TITLE = {"id": "01-title", "layout": "title", "shot": "01-hero",
         "headline": ["Build your own", "aura displays"], "body": "Containers that show the auras you care about."}

CALLOUTS = {"id": "02-spell-categories", "layout": "callouts", "shot": "02-cat", "kicker": "SPELL CATEGORIES",
            "headline": ["Pick a category,", "skip the list"], "body": "Built-in spell categories.",
            "callouts": [
                {"title": "Leave a spell out", "text": "Click X.", "target": [0.29, 0.785]},
                {"title": "Shared categories", "text": "One list.", "target": [0.545, 0.222]},
                {"title": "Buffs and debuffs", "text": "Defensives.", "target": [0.40, 0.47]},
                {"title": "Restore", "text": "One click.", "target": [0.76, 0.318]},
            ]}


class SlidesTest(unittest.TestCase):
    def test_counter_text(self):
        html_doc = build_slide_html(CALLOUTS, {"02-cat": "file:///tmp/x.png"}, _ctx(index=2, total=5))
        self.assertIn("02 / 05", _text(html_doc))

    def test_name_has_no_ka0s_and_no_brand_line(self):
        html_doc = build_slide_html(TITLE, {"01-hero": "file:///tmp/h.png"}, _ctx(name="Ka0s Aura Master"))
        text = _text(html_doc)
        self.assertIn("Aura Master", text)
        self.assertNotIn("Ka0s ", text)
        self.assertNotIn("CURSEFORGE", html_doc.upper())
        self.assertNotIn("KA0S ADDONS", html_doc.upper())

    def test_title_kicker_carries_client_pill(self):
        html_doc = build_slide_html(TITLE, {"01-hero": "file:///tmp/h.png"}, _ctx())
        self.assertIn("RETAIL · WOW FOREVER", _text(html_doc))
        self.assertEqual(client_pill_text("retail"), "RETAIL")
        self.assertEqual(client_pill_text("forever"), "WOW FOREVER")
        self.assertEqual(client_pill_text("retail-pending"), "RETAIL")

    def test_title_fits_its_box(self):
        d = tempfile.mkdtemp()
        small, wide = os.path.join(d, "small.png"), os.path.join(d, "wide.png")
        _png(small, 280, 205); _png(wide, 1790, 500)
        doc = build_slide_html(TITLE, {"01-hero": "file://" + small}, _ctx())
        # a small crop is fitted (enlarged) and centred by slide.css, from its aspect ratio alone
        self.assertIn('class="win title-win fit" src="file://%s" alt="" style="--r:1.3659"' % small, doc)
        doc = build_slide_html(TITLE, {"01-hero": "file://" + wide}, _ctx())
        self.assertIn('style="--r:3.5800"', doc)
        # a crop whose size cannot be read keeps the max-size rule
        doc = build_slide_html(TITLE, {"01-hero": "file:///tmp/missing.png"}, _ctx())
        self.assertIn('class="win title-win" src="file:///tmp/missing.png"', doc)
        css = (Path(__file__).parent / "showcase" / "templates" / "slide.css").read_text()
        self.assertIn(".title-win.fit{", css)

    def test_html_escapes_copy(self):
        slide = dict(TITLE, body="Shows <b>every</b> aura & more")
        html_doc = build_slide_html(slide, {"01-hero": "file:///tmp/h.png"}, _ctx(tagline='Say "hi" <now>'))
        self.assertNotIn("<b>every</b>", html_doc)
        self.assertIn("&lt;b&gt;every&lt;/b&gt; aura &amp; more", html_doc)
        self.assertNotIn("<now>", html_doc)

    def test_fan_lists_every_skin_once(self):
        skins = [Skin(k, "Ka0s Default" if k == "ka0s" else k.title(), ["#101010", "#202020", "#303030", "#ffd100"])
                 for k in SKIN_KEYS]
        slide = {"id": "05-skins", "layout": "skins", "headline": ["One addon,", "your look"], "body": "Skins."}
        uris = {k: "file:///tmp/skin-%s.png" % k for k in SKIN_KEYS}
        html_doc = build_slide_html(slide, uris, _ctx(index=5, total=5), skins)
        labels = re.findall(r'<div class="lbl" data-skin="([^"]+)"', html_doc)
        self.assertEqual(labels, SKIN_KEYS)
        self.assertEqual(html_doc.count("DEFAULT"), 1)
        self.assertEqual(len(re.findall(r'<div class="fan-card"', html_doc)), 9)
        # The default is the flat card on top.
        self.assertRegex(html_doc, r'<div class="fan-card" data-skin="ka0s" style="[^"]*rotate\(0(\.0)?deg\)[^"]*z-index:9')

    def test_fan_fits_portrait_cards_in_the_box(self):
        import os, struct, tempfile, zlib
        from showcase.slides import FAN_BOX, FAN_PIVOT_Y
        def png(path, w, h):
            raw = b"".join(b"\x00" + b"\x00" * (w * 3) for _ in range(h))
            def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
            open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                                   + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
        d = tempfile.mkdtemp()
        wide, tall = os.path.join(d, "wide.png"), os.path.join(d, "tall.png")
        png(wide, 1296, 720); png(tall, 370, 400)
        skins = [Skin("ka0s", "Ka0s Default", ["#101010", "#ffd100"]), Skin("obsidian", "Obsidian", ["#000", "#39f"])]
        slide = {"id": "09-skins", "layout": "skins", "headline": ["a", "b"], "body": "x"}
        doc = build_slide_html(slide, {"ka0s": "file://" + tall, "obsidian": "file://" + wide}, _ctx(index=9, total=9), skins)
        cx, mw, mh = FAN_BOX
        # the portrait card is fitted by height and centred; the landscape one keeps the approved card
        self.assertRegex(doc, r'data-skin="ka0s" style="left:%dpx;width:%dpx;transform-origin:50%% %dpx;' % (cx - 329 // 2, 329, FAN_PIVOT_Y))
        self.assertIn('style="width:329px;height:356px"', doc)
        self.assertRegex(doc, r'data-skin="obsidian" style="left:910px;width:640px;')

    def test_fan_legend_fits_one_row(self):
        from showcase.slides import fan_label_style
        full = ["Ka0s Default", "Obsidian", "Azeroth", "Glass", "High Contrast", "Ember", "WoW Default",
                "WoW Midnight", "WoW Forever"]
        nine = [Skin(k, n, ["#000", "#fff"]) for k, n in zip(SKIN_KEYS, full)]
        self.assertEqual(fan_label_style(nine[:3]), "font-size:18px;gap:22px")
        style = fan_label_style(nine)
        size = int(re.search(r"font-size:(\d+)px", style).group(1))
        self.assertLess(size, 18)
        self.assertGreaterEqual(size, 13)
        html_doc = build_slide_html({"id": "s", "layout": "skins", "headline": ["a", "b"]},
                                    {k: "file:///tmp/%s.png" % k for k in SKIN_KEYS}, _ctx(index=5, total=5), nine)
        self.assertIn('<div class="fan-labels" style="%s">' % style, html_doc)

    def test_grid_style_hero_thumbnails_and_cards(self):
        skins = [Skin(k, "Ka0s Default" if k == "ka0s" else k.title(), ["#101010", "#ffd100"]) for k in SKIN_KEYS]
        with tempfile.TemporaryDirectory() as tmp:
            uris = {}
            for k in SKIN_KEYS:
                _png(os.path.join(tmp, k + ".png"), 80, 40)
                uris[k] = Path(tmp, k + ".png").as_uri()
            slide = {"id": "08-skins", "layout": "skins", "style": "grid", "headline": ["Nine skins,", "one click"],
                     "callouts": [{"title": "Fonts", "text": "Faces."}, {"title": "Bar textures"}]}
            html_doc = build_slide_html(slide, uris, _ctx(index=8, total=8), skins)
        self.assertNotIn('class="fan-card"', html_doc)
        self.assertIn('<div class="grid-hero" data-skin="ka0s"', html_doc)
        cells = re.findall(r'<div class="grid-cell" data-skin="([^"]+)"', html_doc)
        self.assertEqual(cells, SKIN_KEYS[1:])
        self.assertEqual(re.findall(r'<div class="lbl" data-skin="([^"]+)"', html_doc), SKIN_KEYS)
        self.assertEqual(html_doc.count("DEFAULT"), 1)
        # The hero keeps the crop's 2:1 aspect inside its 460 x 440 box.
        self.assertIn("width:460px;height:230px", html_doc)
        self.assertEqual(len(re.findall(r'<div class="card"', html_doc)), 2)
        self.assertIn('<div class="grid-cards"', html_doc)

    def test_callouts_leaders_in_python_ordered_by_target_y(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "crop.png")
            _png(p, 400, 300)
            self.assertEqual(image_size(Path(p).as_uri()), (400, 300))
            html_doc = build_slide_html(CALLOUTS, {"02-cat": Path(p).as_uri()}, _ctx(index=2))
        titles = re.findall(r'<div class="t">([^<]+)</div>', html_doc)
        self.assertEqual(titles, ["Shared categories", "Restore", "Buffs and debuffs", "Leave a spell out"])
        self.assertEqual(len(re.findall(r'<path class="leader"', html_doc)), 4)
        self.assertNotIn("<script", html_doc)
        # each leader ends in a bare white dot: no ringed marker over the content (2.22.0)
        self.assertEqual(len(re.findall(r'<circle [^>]*r="5" fill="#fff"/>', html_doc)), 4)
        self.assertNotIn('r="15"', html_doc)

    def test_callouts_unknown_size_falls_back_to_js(self):
        html_doc = build_slide_html(CALLOUTS, {"02-cat": "file:///nonexistent/crop.png"}, _ctx(index=2))
        self.assertIn("<script", html_doc)
        self.assertEqual(len(re.findall(r'<div class="card"', html_doc)), 4)
        self.assertNotIn('r="15"', html_doc)
        self.assertIn('r="5" fill="#fff"', html_doc)


if __name__ == "__main__":
    unittest.main()
