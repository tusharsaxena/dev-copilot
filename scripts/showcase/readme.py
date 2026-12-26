"""README transforms for the showcase and CurseForge project commands (stdlib only).

`rewrite_screenshots` replaces the image and caption pairs of a README's `## Screenshots` section
with the published gallery, keeping every other line of the section after the new block, and
inserts the section before the first `## ` heading when the README has none.

`set_hero` puts one image (the showcase WebP) on its own line directly below the README's badge
block: the first run of image-only lines after the H1, `<br>` lines inside it included (the
standard's badge row is two lines split by one). A hero already there (an image-only line
after one blank line, its URL ending `.webp` or `.gif`) is replaced, so a rerun keeps one hero.
With no badges it goes directly below the H1; with no H1, at the top.

`absolutize_links` is the README -> CurseForge description transform: every relative link becomes
`https://github.com/<owner>/<repo>/blob/<branch>/<path>` and every relative image
`https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>`. Absolute URLs, pure anchors,
footnote definitions and code (fenced blocks and inline spans) are left alone; anchors and queries on
rewritten links are kept. Indented (4-space) code blocks are not recognized: telling one from a
nested list item's continuation needs a block parser, and no Ka0s README uses them.

Both functions keep the input's line endings (LF or CRLF).
"""

import posixpath
import re
from dataclasses import dataclass
from urllib.parse import quote


@dataclass
class ScreenshotItem:
    caption: str
    url: str
    alt: str


_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_H2 = re.compile(r"^##(?!#)\s")
_SCREENSHOTS = re.compile(r"^##\s+screenshots\s*#*\s*$", re.IGNORECASE)
_CAPTION = re.compile(r"^\s*(\*\*_.+_\*\*|_\*\*.+\*\*_|\*\*.+\*\*)\s*$")
_MD_IMAGE = r"\[?!\[[^\]]*\]\([^)]*\)(?:\]\([^)]*\))?"
_BR_LINE = re.compile(r"^\s*<br\s*/?>\s*$", re.IGNORECASE)
_IMAGE_LINE = re.compile(r"^\s*(?:(?:" + _MD_IMAGE + r"|<img\b[^>]*>)\s*)+$", re.IGNORECASE)

_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
# A bare target may hold balanced parentheses one level deep (`docs/a(b).md`), as CommonMark allows.
_LINK_TARGET = re.compile(
    r"\]\(\s*(<[^>\n]*>|(?:[^\s()]|\([^\s()]*\))+)((?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^)\n]*\)))?\s*)\)"
)
# A reference definition; `[^1]: text` is a footnote, not a link, and is left alone.
_REF_DEF = re.compile(r"^( {0,3}\[(?!\^)[^\]]+\]:[ \t]*)(<[^>\n]*>|\S+)")
_HTML_ATTR = re.compile(r"\b(src|href)(\s*=\s*)([\"'])(.*?)\3", re.IGNORECASE)
# A code span: a backtick run closed by a run of the same length, so ``a ` b`` is one span.
_INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
_IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp", ".ico")


def _split_eol(text):
    """(text with LF endings, the newline to restore)."""
    if "\r\n" in text:
        return text.replace("\r\n", "\n"), "\r\n"
    return text, "\n"


def _code_mask(lines):
    """Per line: True when it is a fence line or inside a fenced code block."""
    mask, fence = [], None
    for line in lines:
        m = _FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)[0]
            mask.append(True)
        elif fence is not None:
            mask.append(True)
            if m and m.group(1)[0] == fence:
                fence = None
        else:
            mask.append(False)
    return mask


def _render(items):
    out = []
    for it in items:
        out += ["**_%s_**" % it.caption, "", "![%s](%s)" % (it.alt, it.url), ""]
    return out


def set_hero(readme, url, alt):
    """The README with `![alt](url)` directly below its badge block (see module doc)."""
    text, eol = _split_eol(readme)
    lines = text.split("\n")
    mask = _code_mask(lines)
    hero = "![%s](%s)" % (alt, url)
    h1 = next((i for i, line in enumerate(lines) if not mask[i] and line.startswith("# ")), None)
    at = 0 if h1 is None else h1 + 1
    i = at
    while i < len(lines) and not lines[i].strip():
        i += 1
    j = i
    while j < len(lines) and not mask[j] and (_IMAGE_LINE.match(lines[j]) or (j > i and _BR_LINE.match(lines[j]))):
        j += 1
    while j > i and _BR_LINE.match(lines[j - 1]):
        j -= 1                        # a trailing <br> is not part of the block
    end = j if j > i else at          # just past the badges, or past the H1
    k = end
    while k < len(lines) and not lines[k].strip():
        k += 1
    if (k < len(lines) and k > end and not mask[k] and _IMAGE_LINE.match(lines[k])
            and re.search(r"\.(?:gif|webp)\)\s*$", lines[k], re.IGNORECASE)):
        lines[k] = hero
        return eol.join(lines)
    rest = lines[end:]
    while rest and not rest[0].strip():
        rest = rest[1:]
    head = lines[:end]
    new = head + ([""] if head else []) + [hero, ""] + rest
    return eol.join(new)


def _collapse(lines):
    """Drop leading/trailing blank lines and squeeze runs of blanks to one."""
    out = []
    for line in lines:
        if not line.strip() and (not out or not out[-1].strip()):
            continue
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


def rewrite_screenshots(readme, items):
    """The README with its `## Screenshots` section rebuilt from items (see module doc)."""
    text, eol = _split_eol(readme)
    lines = text.split("\n")
    mask = _code_mask(lines)
    heads = [i for i, line in enumerate(lines) if not mask[i] and _H2.match(line)]
    start = next((i for i in heads if _SCREENSHOTS.match(lines[i])), None)
    block = _render(items)

    if start is None:
        if heads:
            at = heads[0]
            new = lines[:at] + ["## Screenshots", ""] + block + lines[at:]
        else:
            head = _collapse(lines)
            new = head + ["", "## Screenshots", ""] + block[:-1] + [""]
        return eol.join(new)

    end = next((i for i in heads if i > start), len(lines))
    body = lines[start + 1:end]
    body_mask = mask[start + 1:end]
    kept = _collapse([
        line for line, code in zip(body, body_mask)
        if code or not (_CAPTION.match(line) or _IMAGE_LINE.match(line))
    ])
    section = [lines[start], ""] + block + kept
    if end < len(lines):
        section = _collapse(section) + [""]
        new = lines[:start] + section + lines[end:]
    else:
        new = lines[:start] + _collapse(section) + [""]
    return eol.join(new)


def _absolute(target, image, base_blob, base_raw):
    """The absolute URL for a relative target, or None to leave it as written."""
    t = target[1:-1].strip() if target.startswith("<") and target.endswith(">") else target
    if not t or t.startswith(("#", "//")) or _SCHEME.match(t):
        return None
    path, anchor = (t.split("#", 1) + [None])[:2]
    query = None
    if "?" in path:
        path, query = path.split("?", 1)
    path = path.lstrip("/")
    if not path:
        return None
    path = posixpath.normpath(path)
    if path == "." or path.startswith("../") or path == "..":
        return None
    url = (base_raw if image else base_blob) + quote(path, safe="/-._~!$&'()*+,;=:@%")
    if query is not None:
        url += "?" + query
    if anchor is not None:
        url += "#" + anchor
    return url


def _is_image_bracket(s, close):
    """True when the bracket group ending at s[close] == ']' opens with '!['."""
    depth = 0
    for i in range(close - 1, -1, -1):
        c = s[i]
        if c == "]":
            depth += 1
        elif c == "[":
            if depth == 0:
                return i > 0 and s[i - 1] == "!"
            depth -= 1
    return False


def _rewrite_span(s, base_blob, base_raw):
    def link(m):
        url = _absolute(m.group(1), _is_image_bracket(s, m.start()), base_blob, base_raw)
        return m.group(0) if url is None else "](%s%s)" % (url, m.group(2).rstrip())

    def attr(m):
        url = _absolute(m.group(4), m.group(1).lower() == "src", base_blob, base_raw)
        return m.group(0) if url is None else m.group(1) + m.group(2) + m.group(3) + url + m.group(3)

    s = _LINK_TARGET.sub(link, s)
    return _HTML_ATTR.sub(attr, s)


def absolutize_links(readme, owner_repo, branch):
    """The README with relative links and images made absolute GitHub URLs (see module doc)."""
    base_blob = "https://github.com/%s/blob/%s/" % (owner_repo, branch)
    base_raw = "https://raw.githubusercontent.com/%s/%s/" % (owner_repo, branch)
    text, eol = _split_eol(readme)
    lines = text.split("\n")
    out = []
    for line, code in zip(lines, _code_mask(lines)):
        if code:
            out.append(line)
            continue
        m = _REF_DEF.match(line)
        if m:
            target = m.group(2)
            bare = target.strip("<>").split("#", 1)[0].split("?", 1)[0].lower()
            url = _absolute(target, bare.endswith(_IMAGE_EXT), base_blob, base_raw)
            if url is not None:
                line = m.group(1) + url + line[m.end():]
            out.append(line)
            continue
        parts, at = [], 0
        for m in _INLINE_CODE.finditer(line):
            parts += [_rewrite_span(line[at:m.start()], base_blob, base_raw), m.group(0)]
            at = m.end()
        parts.append(_rewrite_span(line[at:], base_blob, base_raw))
        out.append("".join(parts))
    return eol.join(out)
