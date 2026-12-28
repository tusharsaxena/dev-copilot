#!/usr/bin/env python3
"""Tests for scripts/showcase/readme.py. Run: python3 scripts/test_showcase_readme.py"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase.readme import ScreenshotItem, absolutize_links, rewrite_screenshots, set_hero  # noqa: E402

LINKED_ROW = (
    "![Interface](https://img.shields.io/badge/Midnight-12.1.7-purple)\n"
    "![CurseForge Version](https://img.shields.io/curseforge/v/1698345)\n<br>\n"
    "[![License](https://img.shields.io/badge/License-MIT-orange)](LICENSE)\n"
    "[![Standard](https://img.shields.io/badge/Ka0s-WoW_Addon_Standard-yellow)]"
    "(https://github.com/tusharsaxena/WowAddonStandards)\n"
    "[![Tests](https://img.shields.io/badge/Tests-1238%2F1238_passing-green)](docs/automated-tests/RESULTS.md)\n"
)
BEFORE = "# Aura Master\n\n[![CI](https://img.shields.io/x.svg)](https://github.com/o/r)\n\nIntro.\n\n"
AFTER = "## Usage\n\nType `/am`.\n"
ITEMS = [
    ScreenshotItem("Showcase", "https://media.forgecdn.net/g.gif", "Aura Master showcase"),
    ScreenshotItem("Track every aura", "https://media.forgecdn.net/1.jpg", "Track every aura"),
]
NEW_BLOCK = (
    "**_Showcase_**\n\n![Aura Master showcase](https://media.forgecdn.net/g.gif)\n\n"
    "**_Track every aura_**\n\n![Track every aura](https://media.forgecdn.net/1.jpg)\n\n"
)


class RewriteScreenshots(unittest.TestCase):
    def test_replaces_image_caption_pairs_keeps_other_lines(self):
        section = (
            "## Screenshots\n\n**_A_**\n\n![A](https://media.forgecdn.net/x.jpg)\n\n"
            "_[Watch on YouTube](https://youtu.be/z)_\n\n"
        )
        out = rewrite_screenshots(BEFORE + section + AFTER, ITEMS)
        expected = (
            BEFORE + "## Screenshots\n\n" + NEW_BLOCK
            + "_[Watch on YouTube](https://youtu.be/z)_\n\n" + AFTER
        )
        self.assertEqual(out, expected)

    def test_replaces_linked_images_and_html_images(self):
        section = (
            "## Screenshots\n\n**B**\n\n[![B](https://x/b.png)](https://x/b.png)\n"
            '<img src="media/c.png" alt="c">\n\nMore text here.\n'
        )
        out = rewrite_screenshots("# T\n\n" + section, ITEMS)
        self.assertEqual(out, "# T\n\n## Screenshots\n\n" + NEW_BLOCK + "More text here.\n")

    def test_section_at_eof_ends_with_one_newline(self):
        out = rewrite_screenshots("# T\n\n## Screenshots\n\n![a](u)\n\n\n", ITEMS)
        self.assertEqual(out, "# T\n\n## Screenshots\n\n" + NEW_BLOCK.rstrip("\n") + "\n")

    def test_inserts_section_when_missing(self):
        readme = "# T\n\nbadges\n\nintro\n\n## Usage\n\nuse it\n"
        out = rewrite_screenshots(readme, ITEMS)
        self.assertEqual(
            out, "# T\n\nbadges\n\nintro\n\n## Screenshots\n\n" + NEW_BLOCK + "## Usage\n\nuse it\n"
        )

    def test_inserts_at_end_when_no_heading(self):
        out = rewrite_screenshots("# T\n\nintro\n", ITEMS)
        self.assertEqual(out, "# T\n\nintro\n\n## Screenshots\n\n" + NEW_BLOCK.rstrip("\n") + "\n")

    def test_heading_inside_code_fence_is_not_a_section_bound(self):
        readme = "# T\n\n```\n## Usage\n```\n\n## Usage\n"
        out = rewrite_screenshots(readme, ITEMS)
        self.assertEqual(out, "# T\n\n```\n## Usage\n```\n\n## Screenshots\n\n" + NEW_BLOCK + "## Usage\n")

    def test_screenshots_heading_case_insensitive_and_level_three_kept(self):
        readme = "# T\n\n## screenshots\n\n### Sub\n\n![a](u)\n\n## Usage\n"
        out = rewrite_screenshots(readme, ITEMS)
        self.assertEqual(out, "# T\n\n## screenshots\n\n" + NEW_BLOCK + "### Sub\n\n## Usage\n")

    def test_crlf_preserved(self):
        readme = (BEFORE + "## Screenshots\n\n**_A_**\n\n![A](u)\n\n" + AFTER).replace("\n", "\r\n")
        out = rewrite_screenshots(readme, ITEMS)
        self.assertEqual(out, (BEFORE + "## Screenshots\n\n" + NEW_BLOCK + AFTER).replace("\n", "\r\n"))
        self.assertNotIn("\r\r", out)
        self.assertEqual(out.count("\n"), out.count("\r\n"))


class SetHero(unittest.TestCase):
    BADGES = "# Aura Master (Retail and Forever)\n\n![WoW](https://img.shields.io/a)\n![Tests](https://img.shields.io/b)\n\nIntro text.\n"

    def test_inserts_below_badges(self):
        out = set_hero(self.BADGES, "https://cdn/x-showcase-gif.gif", "Aura Master")
        self.assertEqual(out, "# Aura Master (Retail and Forever)\n\n![WoW](https://img.shields.io/a)\n"
                              "![Tests](https://img.shields.io/b)\n\n![Aura Master](https://cdn/x-showcase-gif.gif)\n\nIntro text.\n")

    def test_rerun_replaces_the_hero(self):
        once = set_hero(self.BADGES, "https://cdn/old.gif", "Old")
        twice = set_hero(once, "https://cdn/new.gif", "New")
        self.assertEqual(twice.count(".gif"), 1)
        self.assertIn("![New](https://cdn/new.gif)", twice)

    def test_no_badges_goes_below_h1_and_crlf_kept(self):
        out = set_hero("# Title\r\n\r\nText.\r\n", "https://cdn/s.gif", "S")
        self.assertEqual(out, "# Title\r\n\r\n![S](https://cdn/s.gif)\r\n\r\nText.\r\n")

    def test_a_br_line_inside_the_badge_block_keeps_it_one_block(self):
        # red under: the badge run ending at the <br> line, which puts the GIF between the two rows
        src = ("# A (Retail)\n\n![Interface](https://img.shields.io/a)\n<br>\n"
               "![Tests](https://img.shields.io/b)\n\nIntro text.\n")
        out = set_hero(src, "https://cdn/s.gif", "S")
        self.assertEqual(out, "# A (Retail)\n\n![Interface](https://img.shields.io/a)\n<br>\n"
                              "![Tests](https://img.shields.io/b)\n\n![S](https://cdn/s.gif)\n\nIntro text.\n")
        self.assertEqual(set_hero(out, "https://cdn/t.gif", "T").count(".gif"), 1)

    def test_a_png_after_badges_is_not_taken_for_the_hero(self):
        src = self.BADGES.replace("Intro text.", "![Shot](https://cdn/a.png)")
        out = set_hero(src, "https://cdn/s.gif", "S")
        self.assertIn("![Shot](https://cdn/a.png)", out)
        self.assertIn("![S](https://cdn/s.gif)", out)

    def test_webp_replaces_a_gif_hero(self):
        out = set_hero(set_hero(self.BADGES, "https://cdn/old.gif", "Old"), "https://cdn/new.webp", "New")
        self.assertNotIn(".gif", out)
        self.assertEqual(out.count(".webp"), 1)
        self.assertEqual(set_hero(out, "https://cdn/new.webp", "New"), out)

    def test_webp_after_badges_with_no_blank_line(self):
        # an image line touching the badges is part of the badge block, never taken for the hero
        for ext in ("gif", "webp"):
            with self.subTest(ext=ext):
                src = self.BADGES.replace("b)\n", "b)\n![Anim](https://cdn/badge.%s)\n" % ext)
                out = set_hero(src, "https://cdn/s.webp", "S")
                self.assertEqual(out, src.replace("\nIntro", "\n![S](https://cdn/s.webp)\n\nIntro"))
                self.assertEqual(set_hero(out, "https://cdn/s.webp", "S"), out)


    def test_a_linked_badge_row_is_one_block(self):
        # License, Standard and Tests are links from standard v2.151.0 (documentation-§1 item 2)
        head = "# A (Retail)\n\n" + LINKED_ROW
        for eol in ("\n", "\r\n"):
            with self.subTest(eol=eol):
                src = (head + "\nIntro text.\n").replace("\n", eol)
                out = set_hero(src, "https://cdn/s.webp", "S")
                self.assertEqual(out, (head + "\n![S](https://cdn/s.webp)\n\nIntro text.\n").replace("\n", eol))
                again = set_hero(out, "https://cdn/t.webp", "T")
                self.assertEqual(again, out.replace("![S](https://cdn/s.webp)", "![T](https://cdn/t.webp)"))


class AbsolutizeLinks(unittest.TestCase):
    def a(self, text):
        return absolutize_links(text, "o/r", "master")

    def test_the_linked_badge_row(self):
        # The page on CurseForge has no repo beside it, so the two relative targets become GitHub links.
        self.assertEqual(self.a(LINKED_ROW), LINKED_ROW
                         .replace("(LICENSE)", "(https://github.com/o/r/blob/master/LICENSE)")
                         .replace("(docs/automated-tests/RESULTS.md)",
                                  "(https://github.com/o/r/blob/master/docs/automated-tests/RESULTS.md)"))

    def test_absolutize_links(self):
        self.assertEqual(self.a("[d](docs/x.md#y)"), "[d](https://github.com/o/r/blob/master/docs/x.md#y)")
        self.assertEqual(
            self.a("![i](./media/a.png)"), "![i](https://raw.githubusercontent.com/o/r/master/media/a.png)"
        )
        self.assertEqual(self.a("[u](#usage)"), "[u](#usage)")
        badge = "![b](https://img.shields.io/badge/x-y-z.svg)"
        self.assertEqual(self.a(badge), badge)
        self.assertEqual(
            self.a('<img src="media/b.png" width="200">'),
            '<img src="https://raw.githubusercontent.com/o/r/master/media/b.png" width="200">',
        )

    def test_absolute_and_scheme_targets_untouched(self):
        for t in ("[x](https://a.b/c)", "[m](mailto:a@b.c)", "[p](//cdn.x/y)", "<a href=\"http://x\">x</a>"):
            self.assertEqual(self.a(t), t)

    def test_linked_image_rewrites_both_parts(self):
        self.assertEqual(
            self.a("[![s](media/s.png)](media/s.png)"),
            "[![s](https://raw.githubusercontent.com/o/r/master/media/s.png)]"
            "(https://github.com/o/r/blob/master/media/s.png)",
        )

    def test_title_angle_brackets_root_slash_and_href(self):
        self.assertEqual(
            self.a('[l](LICENSE "The license")'), '[l](https://github.com/o/r/blob/master/LICENSE "The license")'
        )
        self.assertEqual(self.a("[c](<docs/a b.md>)"), "[c](https://github.com/o/r/blob/master/docs/a%20b.md)")
        self.assertEqual(self.a("[r](/CHANGELOG.md)"), "[r](https://github.com/o/r/blob/master/CHANGELOG.md)")
        self.assertEqual(
            self.a("<a href='docs/x.md'>x</a>"), "<a href='https://github.com/o/r/blob/master/docs/x.md'>x</a>"
        )

    def test_reference_definitions(self):
        self.assertEqual(
            self.a("[logo]: media/logo.png\n[doc]: docs/a.md#b\n[ext]: https://x.y\n"),
            "[logo]: https://raw.githubusercontent.com/o/r/master/media/logo.png\n"
            "[doc]: https://github.com/o/r/blob/master/docs/a.md#b\n[ext]: https://x.y\n",
        )

    def test_code_untouched(self):
        text = "```\n[d](docs/x.md)\n```\nUse `[d](docs/y.md)` here, [z](z.md).\n"
        self.assertEqual(
            self.a(text),
            "```\n[d](docs/x.md)\n```\nUse `[d](docs/y.md)` here, [z](https://github.com/o/r/blob/master/z.md).\n",
        )

    def test_footnote_definition_untouched(self):
        text = "[^1]: Footnote text here.\n"
        self.assertEqual(self.a(text), text)

    def test_target_with_parentheses(self):
        self.assertEqual(self.a("[i](docs/a(b).md)"), "[i](https://github.com/o/r/blob/master/docs/a(b).md)")

    def test_double_backtick_code_span_untouched(self):
        text = "``x ` [h](h.md) `` and [k](k.md)"
        self.assertEqual(self.a(text), "``x ` [h](h.md) `` and [k](https://github.com/o/r/blob/master/k.md)")

    def test_branch_used_and_crlf_preserved(self):
        out = absolutize_links("[d](a.md)\r\nx\r\n", "o/r", "main")
        self.assertEqual(out, "[d](https://github.com/o/r/blob/main/a.md)\r\nx\r\n")


if __name__ == "__main__":
    unittest.main(verbosity=1)
