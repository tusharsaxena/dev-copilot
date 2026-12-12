#!/usr/bin/env python3
"""Tests for scripts/showcase/spec.py. Run: python3 scripts/test_showcase_spec.py"""

import copy
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase.spec import load, match_captures, save, validate  # noqa: E402

# The design's example, completed into a full five-slide deck.
EXAMPLE = {
    "schemaVersion": 1,
    "addon": {"name": "Aura Master", "tagline": "Your buffs and debuffs, your way", "accent": "#5aa9ff"},
    "capture": {"commit": "abc1234", "date": "2026-12-10"},
    "shots": [
        {"id": "01-hero", "file": "01-hero.png", "skin": "ka0s",
         "setup": ["/am test", "Open two containers: bars and icons"],
         "shows": "Containers live in combat"},
        {"id": "02-spell-categories", "file": "02-spell-categories.png", "skin": "ka0s",
         "setup": ["/am config"], "shows": "The category picker"},
        {"id": "03-unlocked", "file": "03-unlocked.png", "skin": "ka0s",
         "setup": ["/am unlock"], "shows": "Unlocked mode"},
    ],
    "slides": [
        {"id": "01-title", "layout": "title", "shot": "01-hero", "crop": "auto",
         "headline": ["Your buffs and debuffs,", "your way"], "body": "Track every aura."},
        {"id": "02-spell-categories", "layout": "callouts", "shot": "02-spell-categories",
         "crop": "auto", "kicker": "SPELL CATEGORIES",
         "headline": ["Pick a category,", "skip the list"],
         "body": "Every container draws from built-in spell categories ...",
         "callouts": [{"title": "Shared categories", "text": "One list per category ...",
                       "target": [0.545, 0.222]}]},
        {"id": "03-unlocked", "layout": "strip", "shot": "03-unlocked", "crop": [10, 20, 800, 600],
         "kicker": "UNLOCKED MODE", "headline": ["Drag it,", "drop it"], "body": "Move anything.",
         "callouts": [{"title": "T%d" % i, "text": "x", "target": [0.1 * i, 0.5]} for i in range(1, 5)]},
        {"id": "04-skins", "layout": "skins", "kicker": "NINE SKINS",
         "headline": ["Nine skins,", "one click"]},
    ],
    "skins": {"surface": "the History browser",
              "shots": {"ka0s": "skin-ka0s.png", "obsidian": "skin-obsidian.png"}},
    "published": {"curseforge": {"projectId": 1698345, "date": "2026-12-10", "images": []}},
}


def deck():
    return copy.deepcopy(EXAMPLE)


def slide(data, sid):
    return next(s for s in data["slides"] if s["id"] == sid)


class Validate(unittest.TestCase):
    def test_valid_example_passes(self):
        self.assertEqual(validate(deck()), [])

    def test_schema_version_must_be_1(self):
        data = deck()
        data["schemaVersion"] = 2
        self.assertTrue(any("schemaVersion" in e for e in validate(data)))

    def test_bad_accent_rejected(self):
        data = deck()
        data["addon"]["accent"] = "5aa9ff"
        self.assertTrue(any("accent" in e for e in validate(data)))

    def test_target_out_of_range_names_slide(self):
        data = deck()
        slide(data, "02-spell-categories")["callouts"][0]["target"] = [1.2, 0.5]
        errors = validate(data)
        self.assertTrue(errors)
        self.assertTrue(any("02-spell-categories" in e and "target" in e for e in errors), errors)

    def test_negative_target_rejected(self):
        data = deck()
        slide(data, "03-unlocked")["callouts"][2]["target"] = [0.5, -0.01]
        self.assertTrue(any("03-unlocked" in e for e in validate(data)))

    def test_six_callouts_rejected(self):
        data = deck()
        s = slide(data, "02-spell-categories")
        s["callouts"] = [{"title": "c%d" % i, "text": "t", "target": [0.1, 0.1 * i]} for i in range(6)]
        errors = validate(data)
        self.assertTrue(any("02-spell-categories" in e and "callouts" in e for e in errors), errors)

    def test_zero_callouts_rejected(self):
        data = deck()
        slide(data, "02-spell-categories")["callouts"] = []
        self.assertTrue(any("02-spell-categories" in e for e in validate(data)))

    def test_strip_needs_exactly_four(self):
        data = deck()
        slide(data, "03-unlocked")["callouts"].pop()
        self.assertTrue(any("03-unlocked" in e and "callouts" in e for e in validate(data)))

    def test_skins_must_be_last(self):
        data = deck()
        data["slides"].insert(1, data["slides"].pop())
        self.assertTrue(any("skins" in e and "last" in e for e in validate(data)), validate(data))

    def test_title_must_be_first_and_unique(self):
        data = deck()
        data["slides"].insert(0, data["slides"].pop(1))
        self.assertTrue(any("title" in e for e in validate(data)))
        data = deck()
        extra = copy.deepcopy(slide(data, "01-title"))
        extra["id"] = "05-title"
        data["slides"].insert(2, extra)
        self.assertTrue(any("title" in e for e in validate(data)))

    def test_unknown_layout_rejected(self):
        data = deck()
        slide(data, "02-spell-categories")["layout"] = "grid"
        self.assertTrue(any("02-spell-categories" in e and "layout" in e for e in validate(data)))

    def test_slide_shot_must_name_a_shot(self):
        data = deck()
        slide(data, "02-spell-categories")["shot"] = "99-missing"
        self.assertTrue(any("02-spell-categories" in e and "99-missing" in e for e in validate(data)))

    def test_crop_shape(self):
        for bad in ([1, 2, 3], [0, 0, -1, 5], [0, 0, 1.5, 5], "manual", [True, 0, 1, 1]):
            data = deck()
            slide(data, "03-unlocked")["crop"] = bad
            self.assertTrue(any("03-unlocked" in e and "crop" in e for e in validate(data)), bad)

    def test_skins_crop_shapes(self):
        # one crop for every skin capture, or a map skin key -> crop; absent means "auto"
        for good in ("auto", [10, 20, 300, 200], {"ka0s": [0, 0, 50, 50]}, {"obsidian": "auto"}):
            data = deck()
            data["skins"]["crop"] = good
            self.assertEqual(validate(data), [], good)
        for bad in ([1, 2, 3], "manual", {"ka0s": [0, 0, -1, 5]}, {"glass": [0, 0, 5, 5]}, 7):
            data = deck()
            data["skins"]["crop"] = bad
            self.assertTrue(any(e.startswith("skins.crop") for e in validate(data)), bad)

    def test_headline_is_two_strings(self):
        data = deck()
        slide(data, "02-spell-categories")["headline"] = ["one line only"]
        self.assertTrue(any("02-spell-categories" in e and "headline" in e for e in validate(data)))

    def test_skins_style_grid_takes_cards_without_targets(self):
        d = deck()
        sk = slide(d, "04-skins")
        sk["style"] = "grid"
        sk["callouts"] = [{"title": "Fonts", "text": "Each skin brings its own faces."}]
        self.assertEqual(validate(d), [])
        sk["callouts"] = [{"title": "T%d" % i} for i in range(5)]
        self.assertTrue(any("0 to 4 callouts" in e for e in validate(d)))
        sk["callouts"] = [{"title": "Fonts", "target": [2, 0.5]}]
        self.assertTrue(any("outside [0, 1]" in e for e in validate(d)))

    def test_skins_style_rejected_elsewhere_or_unknown(self):
        d = deck()
        slide(d, "04-skins")["style"] = "carousel"
        self.assertTrue(any("style is for a skins slide" in e for e in validate(d)))
        d = deck()
        slide(d, "01-title")["style"] = "grid"
        self.assertTrue(any("style is for a skins slide" in e for e in validate(d)))
        d = deck()
        slide(d, "04-skins")["callouts"] = [{"title": "Fonts"}]
        self.assertTrue(any("only a grid skins slide takes callouts" in e for e in validate(d)))

    def test_non_dict_is_one_error(self):
        self.assertEqual(len(validate([])), 1)


class LoadSave(unittest.TestCase):
    def test_round_trip_keeps_order_lf_and_trailing_newline(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "showcase.json")
            data = {"zeta": 1, "alpha": {"b": "é", "a": [1, 2]}}
            save(path, data)
            with open(path, "rb") as f:
                raw = f.read()
            self.assertEqual(raw, '{\n  "zeta": 1,\n  "alpha": {\n    "b": "é",\n    "a": [\n      1,\n'
                                  '      2\n    ]\n  }\n}\n'.encode("utf-8"))
            self.assertEqual(list(load(path)), ["zeta", "alpha"])


    def _git_repo(self, d, attrs=None):
        import subprocess
        subprocess.run(["git", "-C", d, "init", "-q"], check=True)
        if attrs is not None:
            with open(os.path.join(d, ".gitattributes"), "w", encoding="utf-8") as f:
                f.write(attrs)

    def test_save_writes_crlf_where_the_repo_pins_eol_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            self._git_repo(d, "* text=auto eol=crlf\n")
            path = os.path.join(d, "showcase.json")
            with open(path, "wb") as f:
                f.write(b'{\n  "a": 1\n}\n')  # an LF copy: the pin still wins
            save(path, {"a": 1, "b": [2]})
            with open(path, "rb") as f:
                raw = f.read()
            self.assertEqual(raw, b'{\r\n  "a": 1,\r\n  "b": [\r\n    2\r\n  ]\r\n}\r\n')
            self.assertEqual(load(path), {"a": 1, "b": [2]})

    def test_save_keeps_existing_crlf_without_a_pin(self):
        with tempfile.TemporaryDirectory() as d:
            self._git_repo(d)
            path = os.path.join(d, "showcase.json")
            with open(path, "wb") as f:
                f.write(b'{\r\n  "a": 1\r\n}\r\n')
            save(path, {"a": 2})
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b'{\r\n  "a": 2\r\n}\r\n')


SHOTS = [{"id": "01-hero", "file": "01-hero.png"},
         {"id": "02-cats", "file": "02-cats.png"},
         {"id": "03-unlock", "file": "03-unlock.png"}]


class MatchCaptures(unittest.TestCase):
    def test_number_prefix_matches_checklist_number(self):
        files = [("02-WoWScrnShot_b.png", 1.0), ("01-WoWScrnShot_a.png", 2.0), ("3_x.png", 3.0)]
        mapping, errors, how = match_captures(SHOTS, files)
        self.assertEqual(errors, [])
        self.assertEqual(mapping, {"01-hero": "01-WoWScrnShot_a.png", "02-cats": "02-WoWScrnShot_b.png",
                                   "03-unlock": "3_x.png"})
        self.assertEqual(set(how.values()), {"number"})

    def test_number_prefix_uses_place_when_shot_file_has_no_number(self):
        shots = [{"id": "hero", "file": "hero.png"}, {"id": "cats", "file": "cats.png"}]
        mapping, errors, how = match_captures(shots, [("2-b.png", 1.0), ("1-a.png", 2.0)])
        self.assertEqual(errors, [])
        self.assertEqual(mapping, {"hero": "1-a.png", "cats": "2-b.png"})

    def test_shared_number_is_error(self):
        files = [("01-a.png", 1.0), ("01-b.png", 2.0), ("02-c.png", 3.0), ("03-d.png", 4.0)]
        mapping, errors, _ = match_captures(SHOTS, files)
        self.assertNotIn("01-hero", mapping)
        self.assertTrue(any("01-a.png" in e and "01-b.png" in e and "number 1" in e for e in errors), errors)

    def test_unnumbered_files_go_to_skins_in_time_order(self):
        skins = [{"id": "skin:ka0s", "file": "skin-ka0s.png"}, {"id": "skin:glass", "file": "skin-glass.png"}]
        files = [("01-a.png", 1.0), ("02-b.png", 2.0), ("03-c.png", 3.0),
                 ("WoWScrnShot_2.png", 20.0), ("WoWScrnShot_1.png", 10.0)]
        mapping, errors, how = match_captures(SHOTS + skins, files)
        self.assertEqual(errors, [])
        self.assertEqual(mapping["skin:ka0s"], "WoWScrnShot_1.png")
        self.assertEqual(mapping["skin:glass"], "WoWScrnShot_2.png")
        self.assertEqual(how["skin:ka0s"], "skin-order")
        self.assertEqual(how["01-hero"], "number")

    def test_all_unnumbered_keeps_time_order_over_every_shot(self):
        skins = [{"id": "skin:ka0s", "file": "skin-ka0s.png"}]
        files = [("a.png", 1.0), ("b.png", 2.0), ("c.png", 3.0), ("d.png", 4.0)]
        mapping, errors, how = match_captures(SHOTS + skins, files)
        self.assertEqual(errors, [])
        self.assertEqual(list(mapping.values()), ["a.png", "b.png", "c.png", "d.png"])
        self.assertEqual(set(how.values()), {"time-order"})

    def test_match_by_stem_any_case_and_ext(self):
        files = [("03-UNLOCK.jpg", 3.0), ("01-Hero.PNG", 1.0), ("02-cats.jpeg", 2.0)]
        mapping, errors, _ = match_captures(SHOTS, files)
        self.assertEqual(errors, [])
        self.assertEqual(mapping, {"01-hero": "01-Hero.PNG", "02-cats": "02-cats.jpeg",
                                   "03-unlock": "03-UNLOCK.jpg"})

    def test_duplicate_stem_is_error(self):
        files = [("01-Hero.PNG", 1.0), ("01-hero.jpg", 2.0), ("02-cats.png", 3.0), ("03-unlock.png", 4.0)]
        _, errors, _ = match_captures(SHOTS, files)
        self.assertTrue(any("01-Hero.PNG" in e and "01-hero.jpg" in e for e in errors), errors)

    def test_mtime_fallback_order(self):
        files = [("WoWScrnShot_b.png", 20.0), ("01-hero.png", 99.0), ("WoWScrnShot_a.png", 10.0)]
        mapping, errors, _ = match_captures(SHOTS[:3], files + [("WoWScrnShot_c.png", 30.0)])
        self.assertEqual(errors, [])
        self.assertEqual(mapping, {"01-hero": "01-hero.png", "02-cats": "WoWScrnShot_a.png",
                                   "03-unlock": "WoWScrnShot_b.png"})

    def test_missing_shot_named(self):
        files = [("01-hero.png", 1.0), ("random.png", 2.0)]
        mapping, errors, _ = match_captures(SHOTS, files)
        self.assertEqual(mapping, {"01-hero": "01-hero.png", "02-cats": "random.png"})
        self.assertTrue(any("03-unlock" in e for e in errors), errors)
        self.assertFalse(any("01-hero" in e or "02-cats" in e for e in errors), errors)

    def test_dotfiles_ignored(self):
        mapping, errors, _ = match_captures(SHOTS[:1], [(".gitkeep", 0.0), ("x.png", 5.0)])
        self.assertEqual((mapping, errors), ({"01-hero": "x.png"}, []))


if __name__ == "__main__":
    unittest.main()
