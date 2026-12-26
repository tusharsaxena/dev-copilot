"""The animated deck: the fitting (stdlib) and the WebP and GIF encoders (Pillow, venv only).

Every slide is held 2.8 s, the deck loops forever and slides change with a hard cut. A regular file
must be strictly under `LIMIT` bytes (CurseForge refuses one that is not); `HIRES` has no limit.

The fitting works through a caller-supplied `measure` (the renderer encodes each candidate, tests
pass a fake):

- `best_webp`: at 1920 wide, the highest quality from 100 down to 75 that fits; if none does, the
  widest of 1856 down to 1280 that fits at quality 75.
- `best_gif`: of every width from 1920 down to 960 at 256, 192 and 128 colors, the candidate that
  fits with the lowest error against the slides, then the widest.
- `choose`: both of the above; while either has nothing that fits, feature slides are left out of
  both from the end of the deck, keeping the title and the skins slide.

Each GIF frame gets its own palette from Pillow's FASTOCTREE, without dithering. Measured on the Aura
Master (9 slides) and Search Master (7 slides) decks, mean squared error (MSE) against the slides:

                       1152 wide, 256 colors          best_gif under LIMIT
    method             MSE    AM bytes   SM bytes     AM width/MSE   SM width/MSE
    FASTOCTREE         61.9   1,185,020  614,246      1600 / 37.2    1920 / 4.6
    MEDIANCUT          68.4   3,187,173  2,554,544    960 / 122.8    1024 / 64.0
    MEDIANCUT kmeans=1 58.3   3,190,459  2,541,791    1024 / 96.9    1088 / 52.8
    MAXCOVERAGE        91.7   873,514    459,530      1920 / 57.2    1920 / 34.7

At equal width kmeans=1 is a little closer, but its files are about three times the size, so under
the limit it ends up narrow and far from the slides (and takes over ten times as long). What counts
is the error of the file that fits, so FASTOCTREE it is.

Pillow is imported inside `encode` and `inspect`, so the fitting and its tests run without the venv.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

LIMIT = 2_000_000
HOLD_MS = 2800
SIZE = (1920, 1080)
FEATURE_LAYOUTS = ("callouts", "strip")  # droppable; title and skins always stay

WIDTH_STEP = 64  # every step down from 1920 keeps width * 9 // 16 exact
QUALITIES = (100, 95, 90, 85, 80, 75)
WEBP_MIN_WIDTH = 1280
GIF_MIN_WIDTH = 960
GIF_COLORS = (256, 192, 128)


@dataclass(frozen=True)
class Settings:
    fmt: str               # "webp" | "gif"
    width: int             # height is always width * 9 // 16
    quality: int = 0       # webp only; 0 with lossless=True
    colors: int = 0        # gif only
    lossless: bool = False


@dataclass(frozen=True)
class Measured:
    settings: Settings
    bytes: int
    error: float           # mean squared error against the 1920x1080 slides; 0.0 is exact


# measure(settings_list, omitted_ids) -> one Measured per setting, in the same order
Measure = Callable[[list[Settings], list[str]], list[Measured]]

HIRES = (Settings("webp", SIZE[0], lossless=True), Settings("gif", SIZE[0], colors=256))


def fits(n: int) -> bool:
    return n < LIMIT


def _fitting(measure: Measure, candidates: list[Settings], omit: list[str]) -> list[Measured]:
    """The measured candidates that fit, in the order given."""
    return [m for m in measure(candidates, list(omit)) if fits(m.bytes)] if candidates else []


def best_webp(measure: Measure, omit: list[str]) -> Measured | None:
    """The best WebP of the deck without `omit` that fits, or None."""
    coarse = _fitting(measure, [Settings("webp", SIZE[0], quality=q) for q in QUALITIES], omit)
    if coarse:
        best = max(coarse, key=lambda m: m.settings.quality)
        q = best.settings.quality
        above = [Settings("webp", SIZE[0], quality=n) for n in range(q + 1, min(q + 5, 101))]
        return max([best] + _fitting(measure, above, omit), key=lambda m: m.settings.quality)
    narrower = [Settings("webp", w, quality=QUALITIES[-1])
                for w in range(SIZE[0] - WIDTH_STEP, WEBP_MIN_WIDTH - 1, -WIDTH_STEP)]
    return max(_fitting(measure, narrower, omit), key=lambda m: m.settings.width, default=None)


def best_gif(measure: Measure, omit: list[str]) -> Measured | None:
    """The GIF closest to the slides (without `omit`) that fits, or None."""
    candidates = [Settings("gif", w, colors=c)
                  for w in range(SIZE[0], GIF_MIN_WIDTH - 1, -WIDTH_STEP) for c in GIF_COLORS]
    return min(_fitting(measure, candidates, omit),
               key=lambda m: (m.error, -m.settings.width), default=None)


def choose(measure: Measure, slides: list[dict]) -> tuple[Measured | None, Measured | None, list[str]]:
    """(webp, gif, omitted slide ids) with the fewest slides left out that lets both formats fit.

    `slides` is the deck (`[{id, layout}]`, in deck order). Both files leave out the same slides. A
    format is None when it still does not fit with every feature slide left out.
    """
    features = [s["id"] for s in slides if s.get("layout") in FEATURE_LAYOUTS]
    omitted: list[str] = []
    while True:
        webp, gif = best_webp(measure, omitted), best_gif(measure, omitted)
        if (webp and gif) or not features:
            return webp, gif, omitted
        omitted = omitted + [features.pop()]


# ---------------------------------------------------------------- Pillow (venv only)

def _quantize(im, colors: int):
    """`im` on its own palette of `colors` colors, without dithering."""
    from PIL import Image
    return im.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def _durations(im) -> list[int]:
    """How long each frame of the open animation is held, in ms (0 for a still image)."""
    out = []
    for i in range(getattr(im, "n_frames", 1)):
        im.seek(i)
        im.load()  # a WebP frame's duration is only known once it is decoded
        out.append(im.info.get("duration", 0))
    return out


def _error(path: Path, originals: list) -> float:
    """Mean squared channel error of the written file against the 1920x1080 slides.

    Equal neighboring slides are merged into one longer frame, so each slide is compared with the
    frame on screen at the time the slide starts.
    """
    from PIL import Image, ImageChops, ImageStat
    total = count = 0
    with Image.open(path) as im:
        durations = _durations(im)
        frame, start, shown = 0, 0, None
        for i, original in enumerate(originals):
            while frame + 1 < len(durations) and i * HOLD_MS >= start + durations[frame]:
                start += durations[frame]
                frame += 1
            if shown is None or shown[0] != frame:
                im.seek(frame)
                shown = (frame, im.convert("RGB").resize(SIZE, Image.LANCZOS))
            stat = ImageStat.Stat(ImageChops.difference(shown[1], original))
            total += sum(stat.sum2)
            count += sum(stat.count)
    return total / count


def encode(slides: list[Path], out: Path, st: Settings) -> Measured:
    """Write `slides` (images, in deck order) to `out` as `st` says; return what it measures."""
    from PIL import Image
    if not slides:
        raise ValueError("anim.encode: no slides")
    originals = []
    for p in slides:
        with Image.open(p) as im:
            originals.append(im.convert("RGB").resize(SIZE, Image.LANCZOS))
    size = (st.width, st.width * 9 // 16)
    frames = originals if size == SIZE else [f.resize(size, Image.LANCZOS) for f in originals]
    if st.fmt == "gif":
        frames = [_quantize(f, st.colors) for f in frames]
        options = {"optimize": False, "disposal": 1}
    elif st.lossless:
        options = {"method": 6, "lossless": True, "exact": True}
    else:
        options = {"method": 6, "quality": st.quality}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(out, format=st.fmt.upper(), save_all=True, append_images=frames[1:],
                   duration=HOLD_MS, loop=0, **options)
    return Measured(st, out.stat().st_size, _error(out, originals))


def inspect(path: Path) -> dict:
    """What a written animation holds: format, size, frames, total time, loop count and bytes."""
    from PIL import Image
    with Image.open(path) as im:
        durations = _durations(im)
        return {"format": im.format, "width": im.width, "height": im.height,
                "frames": len(durations), "totalMs": sum(durations), "loop": im.info.get("loop"),
                "bytes": Path(path).stat().st_size}
