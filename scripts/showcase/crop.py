"""`crop: "auto"`: find the addon window in a raw capture (Pillow only, venv only).

In the spirit of `LibKa0s/tools/skin_gallery.py`'s `crop_window`, which looks for the outermost
straight edges, but without NumPy and without its "most of the screen width" rule, which misses a
window narrower than about half the screen:

1. Mark every pixel whose summed RGB step from its neighbor above (for horizontal edges) or to its
   left (for vertical edges) exceeds `EDGE_DIFF`.
2. Keep only marks that are part of a straight run at least `min_run` pixels long along the edge
   (an erosion done by repeated shift-and-minimum, in log steps). A window's border is a long
   straight step; the game world's texture is not.
3. The window is the box spanned by the outermost surviving horizontal and vertical edges. A side
   with no edge (a window flush with the screenshot's own border, or a capture with no window at
   all) keeps the image's full extent on that axis.

The result is a proposal: Claude views the crop and may set an explicit `[x, y, w, h]` instead.
Pillow is imported inside the functions so the module imports without the venv.
"""

EDGE_DIFF = 40      # summed RGB step between neighbors that counts as an edge pixel
MIN_RUN_SHARE = 0.08  # a run must cover this share of the image's shorter side ...
MIN_RUN_PX = 40       # ... and at least this many pixels
MIN_BOX_SHARE = 0.1   # a box thinner than this share of the image on an axis is no window


def _edge_mask(img, axis: int):
    """L mask of edge pixels between neighbors along `axis` (0: row above, 1: column to the left)."""
    from PIL import ImageChops
    w, h = img.size
    if axis == 0:
        a, b = img.crop((0, 1, w, h)), img.crop((0, 0, w, h - 1))
    else:
        a, b = img.crop((1, 0, w, h)), img.crop((0, 0, w - 1, h))
    r, g, bl = ImageChops.difference(a, b).split()
    total = ImageChops.add(ImageChops.add(r, g), bl)  # clipped at 255, well above EDGE_DIFF
    return total.point(lambda v: 255 if v > EDGE_DIFF else 0)


def _erode_runs(mask, length: int, axis: int):
    """Keep mask pixels that start a straight run of at least `length` along the edge direction.

    Horizontal edges (axis 0) run along x, vertical ones (axis 1) along y. After the erosion a pixel
    survives only where it and the next length-1 pixels in that direction are all set.
    """
    from PIL import ImageChops
    done = 1
    out = mask
    while done < length:
        shift = min(done, length - done)
        moved = ImageChops.offset(out, -shift, 0) if axis == 0 else ImageChops.offset(out, 0, -shift)
        # offset wraps around: blank the wrapped band so runs never join across the border
        w, h = moved.size
        if axis == 0:
            moved.paste(0, (w - shift, 0, w, h))
        else:
            moved.paste(0, (0, h - shift, w, h))
        out = ImageChops.darker(out, moved)
        done += shift
    return out


def auto_box(img) -> tuple[int, int, int, int]:
    """(x, y, w, h) of the window in `img`, the same shape as a `showcase.json` crop box."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    if w < 3 or h < 3:
        return (0, 0, w, h)
    run = max(MIN_RUN_PX, int(min(w, h) * MIN_RUN_SHARE))
    hbox = _erode_runs(_edge_mask(rgb, 0), min(run, w - 1), 0).getbbox()
    vbox = _erode_runs(_edge_mask(rgb, 1), min(run, h - 1), 1).getbbox()
    # A horizontal-edge mask row r is the step between image rows r and r+1, so the first window row
    # is r+1; the last edge row's exclusive bbox bound is already the first row past the window.
    top, bottom = (hbox[1] + 1, hbox[3]) if hbox else (0, h)
    left, right = (vbox[0] + 1, vbox[2]) if vbox else (0, w)
    if bottom - top < h * MIN_BOX_SHARE:
        top, bottom = 0, h
    if right - left < w * MIN_BOX_SHARE:
        left, right = 0, w
    return (left, top, right - left, bottom - top)


def apply(img, box):
    """`img` cut to `box` ((x, y, w, h)), clamped to the image."""
    x, y, bw, bh = (int(v) for v in box)
    w, h = img.size
    x0, y0 = max(0, min(x, w)), max(0, min(y, h))
    x1, y1 = max(x0 + 1, min(x + bw, w)), max(y0 + 1, min(y + bh, h))
    return img.crop((x0, y0, x1, y1))


# ---------------------------------------------------------------- crop QC
#
# `qc(img, box)` checks that each side of a crop box sits on the window's own edge, and that the
# box holds one window. For each side it looks at the lines parallel to that side, from QC_DEPTH px
# outside the box to QC_DEPTH px inside, and asks where the straight step is: the line where at
# least QC_STRONG of the side's span (its middle, QC_MARGIN trimmed at each end) changes by more
# than EDGE_DIFF from the line before it.
#
# - a step between the first outside line and the box's own edge line: the side is "ok";
# - a two-pixel border (an outlined window flush against another, or a doubled outline): the edge
#   line and the outside line match and both are steps from their other neighbor: also "ok";
# - the nearest step i px further in: "loose", the box keeps i px of what lies outside the window;
# - the nearest step i px further out: "clips", the box cuts i px off the window;
# - no step within QC_DEPTH: "no-edge", the side runs through the window's content or the world;
# - a side flush with the capture's own border: "image-border".
#
# Inside the box, a full-span two-pixel line that steps from both its neighbors and has the color of
# the box's own edge is an "inner border": two windows' outlines side by side, so the box may hold two
# windows (a one-pixel line of that color is the window's own separator and is not flagged).

QC_DEPTH = 12
QC_STRONG = 0.6
QC_MARGIN = 0.05
QC_INNER = 0.9
QC_COHERENT = 0.7     # share of a step's pixels that must change the same way
QC_UNIFORM = 0.8      # share of a line near its median color for the line to count as uniform
QC_SAME = 30          # summed RGB distance under which two line means count as the same color
QC_SIDES = ("top", "bottom", "left", "right")


def _pixels(img) -> list:
    """The image's pixels as a flat list (`get_flattened_data` where Pillow has it)."""
    fn = getattr(img, "get_flattened_data", None)
    return list(fn() if fn else img.getdata())


def _side_line(rgb, box, side: str, i: int):
    """Pixels of the line i px inward from `side` of `box` (i < 0: outside), or None off-image."""
    x, y, w, h = box
    W, H = rgb.size
    mx, my = max(1, int(w * QC_MARGIN)), max(1, int(h * QC_MARGIN))
    if side in ("top", "bottom"):
        row = y + i if side == "top" else y + h - 1 - i
        if not 0 <= row < H:
            return None
        x0, x1 = max(0, x + mx), min(W, x + w - mx)
        return _pixels(rgb.crop((x0, row, x1, row + 1))) if x1 > x0 else None
    col = x + i if side == "left" else x + w - 1 - i
    if not 0 <= col < W:
        return None
    y0, y1 = max(0, y + my), min(H, y + h - my)
    return _pixels(rgb.crop((col, y0, col + 1, y1))) if y1 > y0 else None


def _step_share(a, b) -> float:
    if not a or not b:
        return 0.0
    n = sum(1 for p, q in zip(a, b) if abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) > EDGE_DIFF)
    return n / min(len(a), len(b))


def _mean(line):
    n = len(line)
    return tuple(sum(p[k] for p in line) / n for k in range(3))


def _dist(a, b) -> float:
    return sum(abs(a[k] - b[k]) for k in range(3))


def _uniform(line) -> bool:
    """Most of the line within QC_SAME of its median color: a window's outline or edge, not the world."""
    if not line:
        return False
    med = tuple(sorted(p[k] for p in line)[len(line) // 2] for k in range(3))
    return sum(1 for p in line if _dist(p, med) < QC_SAME) >= QC_UNIFORM * len(line)


def _coherent(a, b) -> bool:
    """Line a -> line b steps the same way (lighter, or darker) along most of the span: an edge.
    Two lines of the world differ too, but in no one direction."""
    if not a or not b:
        return False
    up = down = 0
    for p, q in zip(a, b):
        d = (q[0] + q[1] + q[2]) - (p[0] + p[1] + p[2])
        if d > EDGE_DIFF:
            up += 1
        elif d < -EDGE_DIFF:
            down += 1
    return max(up, down) >= QC_COHERENT * min(len(a), len(b))


def _side_qc(rgb, box, side: str) -> dict:
    lines = {i: _side_line(rgb, box, side, i) for i in range(-QC_DEPTH, QC_DEPTH + 1)}
    if lines[-1] is None:
        return {"verdict": "image-border", "offset": 0}
    uni = {i: _uniform(l) for i, l in lines.items()}
    # strong[i]: a straight step from line i-1 to line i, the same way along the span or into a
    # uniform line; world[i]: one that comes out of a line that is not uniform (the world)
    strong, world = set(), set()
    for i in range(-QC_DEPTH + 1, QC_DEPTH + 1):
        a, b = lines[i - 1], lines[i]
        if a is None or b is None or _step_share(a, b) < QC_STRONG:
            continue
        if uni[i] or _coherent(a, b):
            strong.add(i)
            if not uni[i - 1]:
                world.add(i)
    outer_world = [i for i in world if i < 0]
    if 0 in strong:
        if uni[-1] and outer_world:     # the box edge is an inner line; the window starts further out
            return {"verdict": "clips", "offset": min(outer_world)}
        return {"verdict": "ok", "offset": 0}
    if (-1 in strong and 1 in strong and uni[-1] and uni[0]
            and _dist(_mean(lines[-1]), _mean(lines[0])) < QC_SAME):
        return {"verdict": "ok", "offset": 0, "note": "two-pixel border"}
    pool = world or strong
    if not pool:
        return {"verdict": "no-edge", "offset": None}
    neg = [i for i in pool if i < 0]
    pos = [i for i in pool if i > 0]
    # loose: the nearest edge inward; clips: the outermost world-to-window step outward
    cands = ([min(pos)] if pos else []) + ([min(neg)] if neg else [])
    i = min(cands, key=lambda v: (abs(v), -v))
    return {"verdict": "loose" if i > 0 else "clips", "offset": i}


def _inner_borders(rgb, box) -> list:
    """Full-span lines inside the box that look like a second window's outline."""
    from PIL import Image
    sub = apply(rgb, box)
    w, h = sub.size
    top = _side_line(rgb, box, "top", 0)
    if not top:
        return []
    edge = _mean(top)
    found = []
    for axis, n, length in ((1, w, h), (0, h, w)):
        mask = _edge_mask(sub, axis)          # axis 1: step col c -> c+1; axis 0: row r -> r+1
        size = (mask.size[0], 1) if axis == 1 else (1, mask.size[1])
        prof = _pixels(mask.resize(size, Image.Resampling.BOX))
        share = [v / 255 for v in prof]
        for c in range(QC_DEPTH, n - QC_DEPTH):
            # a 1-px line at c: steps on both sides of it
            # a 2-px line at c, c+1: two outlines side by side (a single 1-px line is the window's
            # own separator, such as a header rule, and is not flagged)
            if share[c - 1] >= QC_INNER and share[c] < QC_INNER and share[c + 1] >= QC_INNER:
                line = _pixels(sub.crop((c, 0, c + 1, h) if axis == 1 else (0, c, w, c + 1)))
                if _dist(_mean(line), edge) < QC_SAME:
                    found.append({"axis": "x" if axis == 1 else "y", "at": c})
    return found


def qc(img, box) -> dict:
    """Edge-by-edge QC of a crop box on `img` (see the block comment above)."""
    rgb = img.convert("RGB")
    box = tuple(int(v) for v in box)
    edges = {s: _side_qc(rgb, box, s) for s in QC_SIDES}
    inner = _inner_borders(rgb, box)
    flags = []
    for s, e in edges.items():
        if e["verdict"] == "loose":
            flags.append("%s side keeps %d px outside the window" % (s, e["offset"]))
        elif e["verdict"] == "clips":
            flags.append("%s side cuts %d px off the window" % (s, -e["offset"]))
        elif e["verdict"] == "no-edge":
            flags.append("%s side is on no window edge (it runs through content or the world)" % s)
    for f in inner:
        flags.append("an inner window border at %s=%d of the crop: the box may hold two windows" % (f["axis"], f["at"]))
    return {"ok": not flags, "edges": edges, "innerBorders": inner, "flags": flags}


def edge_sheet(img, box, out_path) -> None:
    """A zoomed contact sheet of the box's four sides: three samples per side (near each end and
    the middle), QC_DEPTH px on each side of the edge, outside on top, the box edge in red."""
    from PIL import Image, ImageDraw
    rgb = img.convert("RGB")
    x, y, w, h = (int(v) for v in box)
    D, L, Z = QC_DEPTH, 48, 6
    FLIP = {"bottom": Image.Transpose.FLIP_TOP_BOTTOM, "left": Image.Transpose.TRANSPOSE,
            "right": Image.Transpose.TRANSVERSE}
    pw, ph, label = L * Z, 2 * D * Z, 18
    sheet = Image.new("RGB", (3 * pw + 4 * 8 + 70, 4 * (ph + label) + 8), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for r, side in enumerate(QC_SIDES):
        top_y = 8 + r * (ph + label)
        draw.text((8, top_y + label + ph // 2 - 6), side, fill=(230, 230, 230))
        for c, f in enumerate((0.15, 0.5, 0.85)):
            if side in ("top", "bottom"):
                cx = x + int(w * f)
                ey = y if side == "top" else y + h
                region = (cx - L // 2, ey - D, cx + L // 2, ey + D)
            else:
                cy = y + int(h * f)
                ex = x if side == "left" else x + w
                region = (ex - D, cy - L // 2, ex + D, cy + L // 2)
            patch = rgb.crop(region)            # off-image parts come out black
            if side in FLIP:                    # turn every patch so the outside is on top
                patch = patch.transpose(FLIP[side])
            patch = patch.resize((pw, ph), Image.NEAREST)
            px, py = 70 + c * (pw + 8), top_y + label
            sheet.paste(patch, (px, py))
            draw.line((px, py + D * Z, px + pw - 1, py + D * Z), fill=(255, 40, 40), width=1)
            draw.text((px, top_y + 2), "%s %d%%" % (side, int(f * 100)), fill=(200, 200, 200))
    sheet.save(out_path, optimize=True)
