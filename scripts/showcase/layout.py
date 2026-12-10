"""Slide layout math for the showcase deck (stdlib only).

- `order_callouts`: callout cards top-to-bottom by their target's y, so leaders can avoid each other.
- `leader_paths`: right-angle leader lines from each card to its target, one vertical lane per path.
- `fan_positions`: the Fan skins slide, a hand of cards with the default skin flat and in front.

Coordinates are slide pixels, y growing downward.
"""


def order_callouts(callouts: list) -> list:
    """A new list of the callouts sorted by `target[1]` (stable: equal y keeps the given order)."""
    return sorted(callouts, key=lambda c: c["target"][1])


def leader_paths(card_anchors: list, targets: list, gutter_x: float, step: float = 14) -> list:
    """One right-angle polyline per card: anchor -> H -> V -> H -> target.

    `card_anchors[i]` is the point on card i's left edge the leader leaves from, `targets[i]` its
    target; cards sit right of `gutter_x` and targets left of every lane. Pass the pairs ordered by
    target y (`order_callouts`) with anchors also running top to bottom, as the cards are stacked.

    Each path drops or climbs in its own vertical lane at `gutter_x - k * step`. Lane k is chosen so
    no two paths cross: of the paths that climb to their target (target above or level with the
    anchor), the topmost takes the lane nearest the cards; of those that drop, the bottommost does.
    A climbing and a dropping path never overlap in y on their verticals, so the two groups share
    lane numbers.
    """
    if len(card_anchors) != len(targets):
        raise ValueError("leader_paths: %d anchors but %d targets" % (len(card_anchors), len(targets)))
    climbing = [i for i, (a, t) in enumerate(zip(card_anchors, targets)) if t[1] <= a[1]]
    dropping = [i for i, (a, t) in enumerate(zip(card_anchors, targets)) if t[1] > a[1]]
    lane = {}
    for k, i in enumerate(sorted(climbing, key=lambda i: card_anchors[i][1])):
        lane[i] = k
    for k, i in enumerate(sorted(dropping, key=lambda i: -card_anchors[i][1])):
        lane[i] = k
    paths = []
    for i, ((ax, ay), (tx, ty)) in enumerate(zip(card_anchors, targets)):
        x = gutter_x - lane[i] * step
        paths.append([(ax, ay), (x, ay), (x, ty), (tx, ty)])
    return paths


def fan_positions(n: int, step_deg: float = 7.0) -> list:
    """Per skin index: (order offset, angle in degrees, z-index).

    Offsets run 0, +1, -1, +2, -2 ... so index 0 (the default skin) sits flat in the centre and the
    rest alternate right and left; the angle is offset * `step_deg`. The z-index falls with the
    distance from the centre, so the default is the only card on top.
    """
    out = []
    for i in range(n):
        half = (i + 1) // 2
        offset = half if i % 2 else -half
        out.append((offset, float(offset * step_deg), n - abs(offset)))
    return out
