"""The animated deck: the size ladder (stdlib) and the GIF builder (Pillow, venv only).

`ladder` lists the settings tried in order until the GIF fits the 1.9 MB budget: transition frames
8 -> 6 -> 4, then colors 128 -> 96, then width 960 -> 854. `choose` walks it with a caller-supplied
size function (the renderer builds each candidate and measures it; tests pass a fake), and when even
the last step is too big it drops feature slides from the end of the deck, one at a time, keeping
the title and the skins slide.

`build` is a port of the mockup's `mkgif.py`: each slide held ~2.8 s, the same soft-edged wipe
between every pair of slides, one 128-color (or 96) palette quantized from every slide, no
dithering, loop forever. The wipe is the cheapest transition: only a strip changes per frame. On
AuraMaster's 8-slide deck at 960 px and 128 colors, 8 transition frames measured 1.60 MB with the
wipe against 3.81 MB with an iris and 4.21 MB with a slide-over (the mockup's rotation of all three
did not fit until the ladder's last step). Crossfades and pushes change every pixel of every frame
and are not used. Pillow is imported inside `build` so the stdlib half of this
module (and its tests) runs without the venv.
"""

import math
from pathlib import Path
from typing import Callable

BUDGET = 1_900_000
HOLD_MS = 2800
STEP_MS = 45
ASPECT = (16, 9)
TRANSITIONS = ("wipe",)  # one transition for every slide change
FEATURE_LAYOUTS = ("callouts", "strip")  # droppable; title and skins always stay


def _step(frames: int, colors: int, width: int) -> dict:
    return {"frames": frames, "colors": colors, "width": width,
            "height": round(width * ASPECT[1] / ASPECT[0]) // 2 * 2}


def ladder() -> list[dict]:
    """The settings to try, in order (see the module docstring)."""
    return [_step(8, 128, 960), _step(6, 128, 960), _step(4, 128, 960),
            _step(4, 96, 960), _step(4, 96, 854)]


def choose(sizes_by_step: Callable[[dict], int], budget: int = BUDGET,
           slides: list[dict] | None = None) -> tuple[dict, list[str]]:
    """(settings, omitted slide ids) of the first ladder step whose GIF fits `budget` bytes.

    `sizes_by_step(settings)` returns the GIF's size in bytes for those settings; `settings["omit"]`
    lists the slide ids to leave out. `slides` is the deck (`[{id, layout}]`, in deck order); after
    the last ladder step, feature slides (`callouts`, `strip`) are dropped from the end until the
    GIF fits. `settings["fits"]` is False when nothing fits even with every feature slide dropped.
    """
    steps = ladder()
    for st in steps:
        st = dict(st, omit=[])
        if sizes_by_step(st) <= budget:
            return dict(st, fits=True), []
    features = [s["id"] for s in (slides or []) if s.get("layout") in FEATURE_LAYOUTS]
    omitted: list[str] = []
    st = dict(steps[-1], omit=omitted)
    while features:
        omitted = omitted + [features.pop()]
        st = dict(steps[-1], omit=list(omitted))
        if sizes_by_step(st) <= budget:
            return dict(st, fits=True), omitted
    return dict(st, fits=False), omitted


# ---------------------------------------------------------------- Pillow (venv only)

def _ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def _wipe(a, b, t):
    """Soft-edged left-to-right wipe: only a strip changes per frame."""
    from PIL import Image, ImageDraw
    w, h = a.size
    soft = max(8, w // 12)
    m = Image.new("L", (w, h), 0)
    x = int((w + soft) * t)
    d = ImageDraw.Draw(m)
    if x > soft:
        d.rectangle((0, 0, x - soft, h), fill=255)
    for i in range(soft):
        d.line((x - soft + i, 0, x - soft + i, h), fill=255 - int(255 * i / soft))
    return Image.composite(b, a, m)


def _iris(a, b, t):
    """A circle opening from the centre."""
    from PIL import Image, ImageDraw
    w, h = a.size
    m = Image.new("L", (w, h), 0)
    r = int(math.hypot(w, h) / 2 * t)
    ImageDraw.Draw(m).ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=255)
    return Image.composite(b, a, m)


def _slide_over(a, b, t):
    """The new slide slides in over the old one from the right."""
    f = a.copy()
    f.paste(b, (int(a.size[0] * (1 - t)), 0))
    return f


_FX = {"wipe": _wipe, "iris": _iris, "slide-over": _slide_over}


def build(slides: list[Path], out: Path, settings: dict) -> int:
    """Write the GIF of `slides` (images, in deck order) to `out`; return its size in bytes."""
    from PIL import Image
    w, h = settings["width"], settings["height"]
    n = max(1, int(settings["frames"]))
    sl = []
    for p in slides:
        with Image.open(p) as im:
            sl.append(im.convert("RGB").resize((w, h), Image.LANCZOS))
    if not sl:
        raise ValueError("gif.build: no slides")
    frames, durations = [], []
    for i, a in enumerate(sl):
        frames.append(a)
        durations.append(HOLD_MS)
        if len(sl) < 2:
            break
        b = sl[(i + 1) % len(sl)]
        fx = _FX[TRANSITIONS[i % len(TRANSITIONS)]]
        for k in range(1, n):
            frames.append(fx(a, b, _ease(k / n)))
            durations.append(STEP_MS)
    strip = Image.new("RGB", (w, h * len(sl)))
    for i, s in enumerate(sl):
        strip.paste(s, (0, h * i))
    pal = strip.quantize(colors=int(settings["colors"]), method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    q[0].save(out, save_all=True, append_images=q[1:], duration=durations, loop=0,
              optimize=False, disposal=1)
    return out.stat().st_size
