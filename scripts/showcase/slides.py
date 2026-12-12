"""HTML for one 1920x1080 showcase slide (stdlib only).

`build_slide_html` returns a complete HTML document for one slide of the deck, ported from the
approved mockup (`docs/superpowers/specs/2026-12-10-screenshot-showcase-mockup/slides.html` for the
`title`, `callouts` and `strip` layouts, `skins.html?v=1` for the Fan). The render step loads it with
Playwright's `page.set_content` and screenshots it; nothing here needs a browser.

- Every slide: blurred backdrop (`ctx.backdrop_uri`, already blurred by the renderer), the header
  (logo, base name, divider, tagline), the left column (kicker, two-line headline, body) and the
  `NN / NN` counter. No brand line.
- `title`: the hero capture large on the right, fitted to its box and centred in it (a small crop is enlarged); the kicker carries the client pill
  (`client_pill_text` of the roster's Clients value).
- `callouts`: the cropped window in the centre, numbered cards on the right ordered by target y,
  each with a right-angle leader ending in a small white dot on its target (no ring, so the dot
  never covers the element; the target sits just beside the element, not on it). The window's size comes from the
  crop's own PNG/JPEG header (`image_size`), so the leaders are inline SVG computed here with
  `layout.leader_paths`; only when the size cannot be read does a small script place them after load.
- `strip`: a wide capture with four numbered cards along the bottom, no leaders.
- `skins` (the Fan): each skin's capture fanned around a pivot below (`layout.fan_positions`), the
  default (the first skin, as LibKa0s registers it) flat and in front, and one row naming every
  skin with two swatches (its first and last) and a `DEFAULT` pill on the default. `shot_uris` is
  keyed by skin key for this layout; a skin with no URI gets a label but no card.
- `skins` with `"style": "grid"` (hero + grid, `skins.html?v=7`): the default skin large on the
  left, every other skin as a captioned thumbnail in a four-column grid on the right, and up to four
  numbered cards under the grid saying what a skin changes (the slide's `callouts`, no targets).
  Sizes come from each crop's own header, so a portrait or a landscape surface both fit.

`shot_uris` maps a shot id (a skin key for `skins`) to an image URI, normally a `file://` URI of a
crop under `media/screenshots/captures/crops/`.
"""

import base64
import html
import json
import os
import struct
import sys
from dataclasses import dataclass
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

SCRIPTS = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from showcase.layout import fan_positions, leader_paths, order_callouts  # noqa: E402
from showcase.repo import display_name  # noqa: E402

CSS_PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), "templates", "slide.css")

_PILLS = {"retail+forever": "RETAIL · WOW FOREVER", "retail": "RETAIL", "retail-pending": "RETAIL",
          "forever": "WOW FOREVER"}
_NUMBER_WORDS = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN",
                 "ELEVEN", "TWELVE"]

# Callouts geometry (slide pixels). The window fits a box left of the card column; cards have a fixed
# height so their leader anchors are known here; lanes sit in the gutter between window and cards.
WIN_LEFT, WIN_TOP, WIN_MAX_W, WIN_MAX_H = 580, 170, 860, 800
CARD_LEFT, CARD_TOP, CARD_H, CARD_GAP = 1920 - 64 - 300, 190, 136, 18
ANCHOR_DY = 38  # the number circle's centre
GUTTER_X, LANE_STEP = CARD_LEFT - 30, 14
DOT_R = 5  # the leader's end: a bare white dot, no ring (owner ruling 2026-12-12)


@dataclass
class SlideContext:
    name: str            # addon base name; a leading "Ka0s " and color codes are dropped anyway
    tagline: str
    accent: str          # "#rrggbb"
    logo_uri: str        # "" for none
    fonts_dir_uri: str   # folder holding Oxanium-*.ttf and FiraSans-*.ttf (vendored LibKa0s media/fonts)
    client_pill: str     # the roster Clients value ("retail+forever", "retail", "forever")
    index: int           # 1-based slide number
    total: int
    backdrop_uri: str    # "" for none


def client_pill_text(clients: str) -> str:
    """The title kicker's client pill for a roster Clients value; an unknown value is shown upper-cased."""
    value = (clients or "").strip().lower()
    return _PILLS.get(value, (clients or "").strip().upper())


def _read_head(uri: str, n: int = 65536) -> bytes | None:
    try:
        if uri.startswith("data:"):
            meta, _, payload = uri.partition(",")
            raw = base64.b64decode(payload) if meta.endswith(";base64") else unquote(payload).encode("latin-1")
            return raw[:n]
        u = urlparse(uri)
        path = url2pathname(u.path) if u.scheme == "file" else uri
        with open(path, "rb") as f:
            return f.read(n)
    except (OSError, ValueError):
        return None


def image_size(uri: str) -> tuple[int, int] | None:
    """(width, height) from a PNG or JPEG header at a file:// URI, a path or a data: URI; None if unknown."""
    data = _read_head(uri)
    if not data:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
                i += 1 if marker == 0xFF else 2
                continue
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return (w, h)
            i += 2 + seg
    return None


def _e(text) -> str:
    return html.escape(str(text if text is not None else ""), quote=True)


def _css_url(uri: str) -> str:
    return 'url("%s")' % uri.replace("\\", "\\\\").replace('"', '\\"')


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    try:
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        r, g, b = 90, 169, 255
    return "rgba(%d,%d,%d,%s)" % (r, g, b, alpha)


def _head(ctx: SlideContext) -> str:
    fonts = ctx.fonts_dir_uri.rstrip("/")
    faces = "".join(
        "@font-face{font-family:%s;%ssrc:%s}\n" % (fam, "font-weight:%d;" % w if w else "", _css_url("%s/%s" % (fonts, f)))
        for fam, w, f in (("Fira", 0, "FiraSans-Regular.ttf"), ("Fira", 600, "FiraSans-SemiBold.ttf"),
                          ("Ox", 700, "Oxanium-Bold.ttf"), ("Ox", 600, "Oxanium-SemiBold.ttf")))
    root = (":root{--accent:%s;--accent-soft:%s;--accent-line:%s;--warm1:#ffd36b;--warm2:#ff7a3d;"
            "--ink:#eef2f8;--mute:#a9b4c6}\n" % (ctx.accent, _rgba(ctx.accent, .16), _rgba(ctx.accent, .55)))
    with open(CSS_PATH, encoding="utf-8") as f:
        css = f.read()
    return faces + root + css


def _header(ctx: SlideContext) -> str:
    logo = '<img src="%s" alt="">' % _e(ctx.logo_uri) if ctx.logo_uri else ""
    return ('<div class="hdr">%s<span class="name">%s</span><span class="div"></span><span class="tag">%s</span></div>'
            % (logo, _e(display_name(ctx.name)), _e(ctx.tagline)))


def _left(kicker: str, headline, body: str, width: int | None = None) -> str:
    h = list(headline) if isinstance(headline, (list, tuple)) else []
    h += [""] * (2 - len(h))
    style = ' style="width:%dpx"' % width if width else ""
    parts = ['<div class="left"%s>' % style]
    if kicker:
        parts.append('<span class="kicker">★ %s</span>' % _e(kicker))
    if h[0] or h[1]:
        parts.append('<h1>%s<span class="g">%s</span></h1>' % (_e(h[0]), _e(h[1])))
    if body:
        parts.append('<p class="body">%s</p>' % _e(body))
    parts.append("</div>")
    return "".join(parts)


def _card(n: int, c: dict, style: str = "") -> str:
    st = ' style="%s"' % style if style else ""
    text = c.get("text") or ""
    d = '<div class="d">%s</div>' % _e(text) if text else ""
    return '<div class="card"%s><span class="n">%d</span><div class="t">%s</div>%s</div>' % (st, n, _e(c.get("title")), d)


def _win(uri: str, cls: str = "", style: str = "", extra: str = "") -> str:
    attrs = ' class="win %s"' % cls if cls else ' class="win"'
    st = ' style="%s"' % style if style else ""
    return '<img%s src="%s" alt=""%s%s>' % (attrs, _e(uri), st, extra)


def _fit(w: int, h: int) -> tuple[int, int]:
    scale = min(WIN_MAX_W / w, WIN_MAX_H / h)
    return round(w * scale), round(h * scale)


def _title_win(uri: str) -> str:
    """The title capture, scaled to fit the title box (enlarged when small) and centred in it vertically.

    The box itself lives in slide.css (`.title-win.fit`, overridden for the social card), so the
    image carries only its aspect ratio; a crop whose size cannot be read keeps the old max-size rule."""
    size = image_size(uri)
    if not size or not size[0] or not size[1]:
        return _win(uri, "title-win")
    return _win(uri, "title-win fit", "--r:%.4f" % (size[0] / size[1]))


def _pt(p) -> str:
    return "%s %s" % (round(p[0], 1), round(p[1], 1))


def _callouts(slide: dict, uri: str) -> tuple[str, str]:
    """(body html, script) for a callouts slide; the script is empty when leaders are computed here."""
    callouts = order_callouts(slide.get("callouts") or [])
    tops = [CARD_TOP + i * (CARD_H + CARD_GAP) for i in range(len(callouts))]
    cards = "".join(_card(i + 1, c, "top:%dpx;height:%dpx" % (tops[i] - CARD_TOP, CARD_H))
                    for i, c in enumerate(callouts))
    cards_html = '<div class="cards">%s</div>' % cards
    size = image_size(uri) if uri else None
    if not size or not size[0] or not size[1]:
        targets = json.dumps([list(c["target"]) for c in callouts])
        win = _win(uri, style="left:%dpx;top:%dpx;max-width:%dpx;max-height:%dpx" % (WIN_LEFT, WIN_TOP, WIN_MAX_W, WIN_MAX_H),
                   extra=' id="win"')
        svg = '<svg class="lead" id="lead" width="1920" height="1080"></svg>'
        return win + cards_html + svg, _leader_script(targets, tops)
    w, h = _fit(*size)
    top = WIN_TOP + (WIN_MAX_H - h) // 2
    win = _win(uri, style="left:%dpx;top:%dpx;width:%dpx;height:%dpx" % (WIN_LEFT, top, w, h))
    anchors = [(CARD_LEFT, t + ANCHOR_DY) for t in tops]
    targets = [(WIN_LEFT + w * c["target"][0], top + h * c["target"][1]) for c in callouts]
    paths = leader_paths(anchors, targets, GUTTER_X, LANE_STEP)
    svg = ['<svg class="lead" width="1920" height="1080" viewBox="0 0 1920 1080">']
    for path, (tx, ty) in zip(paths, targets):
        d = "M" + " L".join(_pt(p) for p in path)
        svg.append('<path class="leader" d="%s" fill="none" stroke="var(--accent-line)" stroke-width="2.5"/>' % d)
        svg.append('<circle cx="%s" cy="%s" r="%d" fill="#fff"/>' % (round(tx, 1), round(ty, 1), DOT_R))
    svg.append("</svg>")
    return win + cards_html + "".join(svg), ""


def _leader_script(targets_json: str, tops: list) -> str:
    """Fallback when the crop's size is unknown: the same lanes as layout.leader_paths, after load."""
    anchors = json.dumps([[CARD_LEFT, t + ANCHOR_DY] for t in tops])
    return ("<script>window.addEventListener('load',function(){"
            "var w=document.getElementById('win').getBoundingClientRect(),T=%s,A=%s,G=%d,S=%d,h='',lane={};"
            "var P=T.map(function(t,i){return [w.left+w.width*t[0],w.top+w.height*t[1]];});"
            "var up=[],dn=[];P.forEach(function(p,i){(p[1]<=A[i][1]?up:dn).push(i);});"
            "up.sort(function(a,b){return A[a][1]-A[b][1];}).forEach(function(i,k){lane[i]=k;});"
            "dn.sort(function(a,b){return A[b][1]-A[a][1];}).forEach(function(i,k){lane[i]=k;});"
            "P.forEach(function(p,i){var x=G-lane[i]*S;"
            "h+='<path class=\"leader\" d=\"M'+A[i][0]+' '+A[i][1]+' L'+x+' '+A[i][1]+' L'+x+' '+p[1]+' L'+p[0]+' '+p[1]+'\" "
            "fill=\"none\" stroke=\"var(--accent-line)\" stroke-width=\"2.5\"/>'+"
            "'<circle cx=\"'+p[0]+'\" cy=\"'+p[1]+'\" r=\"%d\" fill=\"#fff\"/>';});"
            "document.getElementById('lead').innerHTML=h;});</script>" % (targets_json, anchors, GUTTER_X, LANE_STEP, DOT_R))


def _skin_label(skin, is_default: bool) -> str:
    label = _label_text(skin, is_default)
    pill = ' <span class="pill">DEFAULT</span>' if is_default else ""
    sw = skin.swatches[:1] + skin.swatches[-1:] if len(skin.swatches) > 1 else list(skin.swatches)
    chips = "".join('<i style="background:%s"></i>' % _e(c) for c in sw)
    return '<div class="lbl" data-skin="%s">%s%s <span class="sw">%s</span></div>' % (_e(skin.key), _e(label), pill, chips)


FAN_BOX = (1230, 640, 356)   # card centre x, max width, max height: the approved landscape card
FAN_PIVOT_Y = 819            # px below a card's top edge that every card turns around


def _fan(skins: list, shot_uris: dict) -> str:
    """The Fan: each card fitted inside FAN_BOX, so a portrait or near-square capture (a skin
    picker) gets a narrower card rather than one that runs into the legend; every card shares
    the centre line and the pivot, so the hand spreads the same way whatever the shape."""
    pos = fan_positions(len(skins))
    cx, max_w, max_h = FAN_BOX
    cards = []
    # Back to front, so the default (index 0) comes last; z-index decides the stacking anyway.
    for i in reversed(range(len(skins))):
        uri = shot_uris.get(skins[i].key)
        if not uri:
            continue
        _, angle, z = pos[i]
        w, h = _contain(image_size(uri), max_w, max_h)
        cards.append('<div class="fan-card" data-skin="%s" style="left:%dpx;width:%dpx;'
                     'transform-origin:50%% %dpx;transform:rotate(%sdeg);z-index:%d">'
                     '<img src="%s" alt="" style="width:%dpx;height:%dpx"></div>'
                     % (_e(skins[i].key), cx - w // 2, w, FAN_PIVOT_Y, angle, z, _e(uri), w, h))
    labels = "".join(_skin_label(s, i == 0) for i, s in enumerate(skins))
    return "".join(cards) + '<div class="fan-labels" style="%s">%s</div>' % (fan_label_style(skins), labels)


GRID_HERO = (560, 200, 460, 440)    # left, top, max width, max height of the default skin
GRID_LEFT, GRID_RIGHT = 1080, 1856  # the thumbnail grid's horizontal extent
GRID_COLS, GRID_GAP_X, GRID_GAP_Y = 4, 20, 18
GRID_THUMB_MAX_H = 170
GRID_LABEL_H = 34                   # a thumbnail's caption row
GRID_CARDS_GAP = 56                 # grid bottom to the cards


def _contain(size, max_w: int, max_h: int) -> tuple[int, int]:
    w, h = size if size else (16, 9)
    scale = min(max_w / w, max_h / h)
    return round(w * scale), round(h * scale)


def _grid(skins: list, shot_uris: dict, callouts: list) -> str:
    """The hero + grid skins slide: default large on the left, the rest as thumbnails, cards below."""
    out = []
    if skins:
        hl, ht, hw, hh = GRID_HERO
        uri = shot_uris.get(skins[0].key)
        if uri:
            w, h = _contain(image_size(uri), hw, hh)
            out.append('<div class="grid-hero" data-skin="%s" style="left:%dpx;top:%dpx;width:%dpx">%s%s</div>'
                       % (_e(skins[0].key), hl, ht, w,
                          _win(uri, "grid-hero-img", "width:%dpx;height:%dpx" % (w, h)), _skin_label(skins[0], True)))
    rest = skins[1:]
    col_w = (GRID_RIGHT - GRID_LEFT - GRID_GAP_X * (GRID_COLS - 1)) // GRID_COLS
    sizes = [_contain(image_size(shot_uris[s.key]), col_w, GRID_THUMB_MAX_H) if shot_uris.get(s.key) else None
             for s in rest]
    row_h = max([sz[1] for sz in sizes if sz] or [GRID_THUMB_MAX_H]) + GRID_LABEL_H
    for i, (s, sz) in enumerate(zip(rest, sizes)):
        x = GRID_LEFT + (i % GRID_COLS) * (col_w + GRID_GAP_X)
        y = GRID_HERO[1] + (i // GRID_COLS) * (row_h + GRID_GAP_Y)
        img = _win(shot_uris[s.key], "grid-thumb", "width:%dpx;height:%dpx" % sz) if sz else ""
        out.append('<div class="grid-cell" data-skin="%s" style="left:%dpx;top:%dpx;width:%dpx">%s%s</div>'
                   % (_e(s.key), x, y, col_w, img, _skin_label(s, False)))
    rows = (len(rest) + GRID_COLS - 1) // GRID_COLS
    if callouts:
        top = GRID_HERO[1] + rows * row_h + max(0, rows - 1) * GRID_GAP_Y + GRID_CARDS_GAP
        cards = "".join(_card(i + 1, c) for i, c in enumerate(callouts[:4]))
        out.append('<div class="grid-cards" style="left:%dpx;top:%dpx;width:%dpx">%s</div>'
                   % (GRID_LEFT - 40, top, GRID_RIGHT - GRID_LEFT + 40, cards))
    return "".join(out)


FAN_LABEL_WIDTH = 1256          # px between .fan-labels' left (600) and right (64) edges
FAN_LABEL_SIZES = (18, 16, 15, 14, 13)


def _label_text(skin, is_default: bool) -> str:
    label = skin.label
    if is_default and label.endswith(" Default"):
        label = label[:-len(" Default")]
    return label


def fan_label_style(skins: list) -> str:
    """Inline font-size/gap for the skin legend: the largest step whose estimated width fits one row.

    Oxanium semibold runs about 0.6 em a character; each label also carries its swatch chips and
    an inner gap, and the default label its DEFAULT pill. Nine full skin names do not fit at 18 px.
    """
    names = [_label_text(s, i == 0) for i, s in enumerate(skins)]
    for size in FAN_LABEL_SIZES:
        gap = round(size * 1.2)
        width = sum(len(n) * size * 0.6 + 8 + 30 for n in names) + gap * max(0, len(names) - 1)
        width += 5.5 * size if names else 0
        if width <= FAN_LABEL_WIDTH:
            return "font-size:%dpx;gap:%dpx" % (size, gap)
    size = FAN_LABEL_SIZES[-1]
    return "font-size:%dpx;gap:%dpx" % (size, round(size * 1.2))


def build_slide_html(slide: dict, shot_uris: dict, ctx: SlideContext, skins: list | None = None) -> str:
    """A complete HTML document for one 1920x1080 slide (see the module docstring)."""
    layout = slide.get("layout")
    uri = shot_uris.get(slide.get("shot") or "", "")
    kicker = slide.get("kicker") or ""
    script = ""
    width = None
    if layout == "title":
        kicker = client_pill_text(ctx.client_pill) or kicker
        width = 470
        content = _title_win(uri) if uri else ""
    elif layout == "callouts":
        content, script = _callouts(slide, uri)
    elif layout == "strip":
        width = 440
        cards = "".join(_card(i + 1, c) for i, c in enumerate(slide.get("callouts") or []))
        content = (_win(uri, "strip-win") if uri else "") + '<div class="strip">%s</div>' % cards
    elif layout == "skins":
        skins = list(skins or [])
        if not kicker:
            n = len(skins)
            kicker = "%s SKINS" % (_NUMBER_WORDS[n] if n < len(_NUMBER_WORDS) else n)
        if slide.get("style") == "grid":
            width = 470
            content = _grid(skins, shot_uris, slide.get("callouts") or [])
        else:
            width = 460
            content = _fan(skins, shot_uris)
    else:
        raise ValueError("slide %s: unknown layout %r" % (slide.get("id"), layout))
    backdrop = '<div class="bg" style="background-image:%s"></div>' % _e(_css_url(ctx.backdrop_uri)) if ctx.backdrop_uri else ""
    counter = '<div class="count"><b>%02d</b> / %02d</div>' % (ctx.index, ctx.total)
    title = "%s: %s" % (display_name(ctx.name), slide.get("id", ""))
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>%s</title>\n<style>\n%s</style></head>\n"
            "<body>\n<section class=\"slide\" id=\"%s\" data-layout=\"%s\">%s<div class=\"shade\"></div>%s%s%s%s</section>\n%s</body></html>\n"
            % (_e(title), _head(ctx), _e(slide.get("id", "")), _e(layout), backdrop, _header(ctx),
               _left(kicker, slide.get("headline"), slide.get("body") or "", width), content, counter, script))
