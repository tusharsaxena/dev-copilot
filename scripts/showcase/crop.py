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
