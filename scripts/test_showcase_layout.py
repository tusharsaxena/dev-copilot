#!/usr/bin/env python3
"""Tests for scripts/showcase/skindefs.py and scripts/showcase/layout.py.

Run: python3 scripts/test_showcase_layout.py
"""

import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)

from showcase.layout import fan_positions, leader_paths, order_callouts  # noqa: E402
from showcase.skindefs import Skin, parse_skindefs  # noqa: E402

# The two shapes LibKa0s uses: SkinDefs.lua registers Ka0s Default through lib:RegisterSkin{...};
# SkinDefsOthers.lua defines a register(...) helper (itself calling RegisterSkin with variables, which
# must not count as a skin) and registers the rest through it.
SKINDEFS = '''local lib = LibStub("LibKa0s-Skin-1.0")
local KA0S = {}

lib:RegisterSkin({
  key = "ka0s",
  label = "Ka0s Default",
  desc = "Today's look: dark panels, hard 1px black edges, gold titles.",
  swatches = { "#0f0f14", "#1d1805", "#3d3d45", "#ffd100" },
  tokens = KA0S,
})'''

SKINDEFS_OTHERS = '''local function register(key, label, desc, swatches, tokens)
  lib:RegisterSkin({ key = key, label = label, desc = desc, swatches = swatches, tokens = tokens })
end

-- Obsidian.
register("obsidian", "Obsidian", "True black and flat, \\"hairline\\" edges, one cool blue accent.",
  { "#0a0a0b", "#202024", "#141416", "#4DB8FF" }, {
    font = "Ka0s Expressway",
  })
'''


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _on_segment(p, a, b):
    return (min(a[0], b[0]) - 1e-9 <= p[0] <= max(a[0], b[0]) + 1e-9
            and min(a[1], b[1]) - 1e-9 <= p[1] <= max(a[1], b[1]) + 1e-9)


def _segments_touch(p1, p2, q1, q2):
    """True when segments p1p2 and q1q2 share any point (crossing, touching or overlapping)."""
    d1, d2 = _cross(q1, q2, p1), _cross(q1, q2, p2)
    d3, d4 = _cross(p1, p2, q1), _cross(p1, p2, q2)
    if ((d1 > 0 > d2) or (d1 < 0 < d2)) and ((d3 > 0 > d4) or (d3 < 0 < d4)):
        return True
    return ((d1 == 0 and _on_segment(p1, q1, q2)) or (d2 == 0 and _on_segment(p2, q1, q2))
            or (d3 == 0 and _on_segment(q1, p1, p2)) or (d4 == 0 and _on_segment(q2, p1, p2)))


def _segments(path):
    return [(path[k], path[k + 1]) for k in range(len(path) - 1) if path[k] != path[k + 1]]


class SkinDefsTest(unittest.TestCase):
    def test_parse_skindefs_order_and_swatches(self):
        skins = parse_skindefs([SKINDEFS, SKINDEFS_OTHERS])
        self.assertEqual([s.key for s in skins], ["ka0s", "obsidian"])
        self.assertEqual(skins[0], Skin("ka0s", "Ka0s Default", ["#0f0f14", "#1d1805", "#3d3d45", "#ffd100"]))
        self.assertEqual(skins[1].label, "Obsidian")
        self.assertEqual(skins[1].swatches, ["#0a0a0b", "#202024", "#141416", "#4db8ff"])

    def test_parse_skindefs_keeps_file_order(self):
        # The files are read in the order given; a file without a trailing newline does not glue its
        # last line onto the next file's first register(...) line.
        skins = parse_skindefs([SKINDEFS_OTHERS.rstrip("\n"), SKINDEFS])
        self.assertEqual([s.key for s in skins], ["obsidian", "ka0s"])
        skins = parse_skindefs([SKINDEFS, 'register("ember", "Ember", "Charred.", { "#1a0e0a" }, {})'])
        self.assertEqual([s.key for s in skins], ["ka0s", "ember"])

    def test_parse_skindefs_empty(self):
        self.assertEqual(parse_skindefs([]), [])
        self.assertEqual(parse_skindefs(["-- nothing here"]), [])


class LayoutTest(unittest.TestCase):
    def test_order_callouts_by_y(self):
        cs = [{"title": "c", "target": [0.1, 0.8]}, {"title": "a", "target": [0.9, 0.2]},
              {"title": "b1", "target": [0.5, 0.5]}, {"title": "b2", "target": [0.2, 0.5]}]
        self.assertEqual([c["title"] for c in order_callouts(cs)], ["a", "b1", "b2", "c"])
        self.assertEqual([c["title"] for c in cs], ["c", "a", "b1", "b2"])  # input untouched

    def test_leader_paths_shape(self):
        paths = leader_paths([(1500.0, 300.0)], [(400.0, 600.0)], 1470.0)
        self.assertEqual(paths, [[(1500.0, 300.0), (1470.0, 300.0), (1470.0, 600.0), (400.0, 600.0)]])

    def test_leader_paths_do_not_cross(self):
        rng = random.Random(20261210)
        for trial in range(500):
            n = rng.randint(1, 5) if trial else 4
            callouts = [{"target": [rng.random(), rng.random()]} for _ in range(n)]
            ordered = order_callouts(callouts)
            win_x, win_y, win_w, win_h = 160.0, 120.0, 1200.0, 840.0
            targets = [(win_x + c["target"][0] * win_w, win_y + c["target"][1] * win_h) for c in ordered]
            y = rng.uniform(100, 400)
            anchors = []
            for _ in range(n):  # cards stacked top to bottom with uneven spacing
                anchors.append((1500.0, y))
                y += rng.uniform(120, 180)
            paths = leader_paths(anchors, targets, 1440.0)
            self.assertEqual(len(paths), n)
            for i, p in enumerate(paths):
                self.assertEqual(p[0], anchors[i])
                self.assertEqual(p[-1], targets[i])
                for a, b in _segments(p):  # right angles only
                    self.assertTrue(a[0] == b[0] or a[1] == b[1], (trial, p))
            for i in range(n):
                for j in range(i + 1, n):
                    for s in _segments(paths[i]):
                        for t in _segments(paths[j]):
                            self.assertFalse(_segments_touch(s[0], s[1], t[0], t[1]),
                                             "trial %d: paths %d and %d meet: %r / %r"
                                             % (trial, i, j, paths[i], paths[j]))

    def test_leader_paths_lanes_left_of_gutter(self):
        anchors = [(1500.0, 200.0 + 150 * i) for i in range(4)]
        targets = [(300.0, 100.0), (500.0, 250.0), (700.0, 900.0), (900.0, 950.0)]
        paths = leader_paths(anchors, targets, 1440.0, step=14)
        lanes = [p[1][0] for p in paths]
        self.assertTrue(all(x <= 1440.0 for x in lanes))
        self.assertTrue(all((1440.0 - x) % 14 == 0 for x in lanes))

    def test_leader_paths_mismatched_lengths(self):
        with self.assertRaises(ValueError):
            leader_paths([(0.0, 0.0)], [], 10.0)

    def test_fan_default_flat_in_front(self):
        fan = fan_positions(9)
        self.assertEqual(len(fan), 9)
        max_z = max(z for _, _, z in fan)
        self.assertEqual(fan[0], (0, 0.0, max_z))
        self.assertEqual([o for o, _, _ in fan], [0, 1, -1, 2, -2, 3, -3, 4, -4])
        self.assertEqual(sorted(a for _, a, _ in fan), sorted(-a for _, a, _ in fan))  # symmetric
        for o, a, z in fan:
            self.assertAlmostEqual(a, o * 7.0)
            self.assertEqual(z, max_z - abs(o))
        self.assertEqual(sum(1 for _, _, z in fan if z == max_z), 1)

    def test_fan_step_and_small_counts(self):
        self.assertEqual(fan_positions(0), [])
        self.assertEqual(fan_positions(1), [(0, 0.0, 1)])
        self.assertEqual([a for _, a, _ in fan_positions(3, step_deg=5.0)], [0.0, 5.0, -5.0])


if __name__ == "__main__":
    unittest.main()
