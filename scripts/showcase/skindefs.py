"""Ka0s skin definitions read out of an addon's vendored LibKa0s (stdlib only).

`parse_skindefs` takes the texts of `libs/LibKa0s/SkinDefs.lua` and `SkinDefsOthers.lua`, in that
order, and returns every skin in registration order with its key, label and preview swatches. It is
a port of the parser in `LibKa0s/tools/skin_gallery.py`, so a new or renamed skin needs no change
here. Two registration shapes exist:

- Ka0s Default: `lib:RegisterSkin({ key = "...", label = "...", ..., swatches = { "#rrggbb", ... } })`
- the rest: the file's helper, `register("key", "Label", "desc", { "#rrggbb", ... }, { tokens })`

The helper's own body calls `RegisterSkin` with variables (`key = key`), which never matches the
first pattern because it requires a quoted key.
"""

import re
from dataclasses import dataclass, field

_REGISTER_SKIN = re.compile(r'RegisterSkin\(\{\s*key\s*=\s*"([^"]+)",\s*label\s*=\s*"([^"]+)"(.*?)\}\)', re.S)
_SWATCHES_FIELD = re.compile(r'swatches\s*=\s*\{([^}]*)\}')
_REGISTER_HELPER = re.compile(r'^register\("([^"]+)",\s*"([^"]+)",\s*"(?:[^"\\]|\\.)*",\s*\{([^}]*)\}', re.M)
_HEX = re.compile(r'#([0-9a-fA-F]{6})')


@dataclass
class Skin:
    key: str
    label: str
    swatches: list = field(default_factory=list)  # "#rrggbb", lower case, in definition order


def parse_skindefs(texts: list) -> list:
    """Every skin defined in `texts` (files in load order), in registration order."""
    # Join with a newline so a file without a trailing newline cannot glue its last line onto the
    # next file's first `register(` line (the helper pattern is anchored at line start).
    src = "\n".join(texts)
    found = []
    for m in _REGISTER_SKIN.finditer(src):
        sw = _SWATCHES_FIELD.search(m.group(3))
        found.append((m.start(), m.group(1), m.group(2), sw.group(1) if sw else ""))
    for m in _REGISTER_HELPER.finditer(src):
        found.append((m.start(), m.group(1), m.group(2), m.group(3)))
    found.sort(key=lambda t: t[0])
    return [Skin(key, label, ["#" + h.lower() for h in _HEX.findall(sw)]) for _, key, label, sw in found]
