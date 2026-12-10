#!/usr/bin/env python3
"""Tests for scripts/showcase/readme.py. Run: python3 scripts/test_showcase_readme.py"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase.readme import ScreenshotItem, absolutize_links, rewrite_screenshots  # noqa: E402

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


class AbsolutizeLinks(unittest.TestCase):
    def a(self, text):
        return absolutize_links(text, "o/r", "master")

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
