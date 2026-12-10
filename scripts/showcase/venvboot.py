"""The managed venv the showcase renderer runs in (stdlib only).

Pillow and Playwright live in `~/.claude/dev-copilot/showcase/venv/`, outside every repo, so the
plugin itself stays stdlib-only. `status` reports what is there; `ensure` creates the venv and
installs the pinned packages, but only when the caller passes `confirm` (the owner's OK): without it
it prints what it would install and returns 3. Playwright's Chromium is looked for in the existing
`~/.cache/ms-playwright` first (the pinned Playwright expects its revision there) and downloaded only
when none launches.

Named `venvboot`, not `venv`: `cli.py` runs as a script, so a module here named after a stdlib
module would shadow it.
"""

import json
import os
import subprocess
import sys

# Playwright 1.61 drives Chromium revision 1228, the headless shell already in ~/.cache/ms-playwright.
PILLOW_PIN = "pillow==13.0.0"
PLAYWRIGHT_PIN = "playwright==1.61.0"
PINS = [PILLOW_PIN, PLAYWRIGHT_PIN]

EXIT_NEEDS_CONFIRM = 3
PROBE_TIMEOUT = 90
INSTALL_TIMEOUT = 900


def venv_dir() -> str:
    """The venv path for the current HOME (read at call time, so tests can redirect it)."""
    return os.path.join(os.path.expanduser("~"), ".claude", "dev-copilot", "showcase", "venv")


VENV = venv_dir()


def venv_python(root: str | None = None) -> str:
    return os.path.join(root or venv_dir(), "bin", "python")


# Runs inside the venv's Python; prints one JSON object.
_PROBE = r"""
import json, sys
from importlib import metadata
out = {"pillow": None, "playwright": None, "chromium_ok": False, "chromium_error": None}
for key, dist in (("pillow", "pillow"), ("playwright", "playwright")):
    try:
        out[key] = metadata.version(dist)
    except metadata.PackageNotFoundError:
        pass
if out["playwright"] and "--chromium" in sys.argv:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            b.close()
        out["chromium_ok"] = True
    except Exception as e:  # any launch failure means "not usable"
        out["chromium_error"] = str(e).splitlines()[0] if str(e) else type(e).__name__
print(json.dumps(out))
"""


def _probe(py: str, chromium: bool = True) -> dict:
    args = [py, "-c", _PROBE] + (["--chromium"] if chromium else [])
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=PROBE_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        return {"probe_error": str(e)}
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"probe_error": (r.stderr or r.stdout).strip()[-400:]}


def status() -> dict:
    """{exists, python, pillow, playwright, chromium_ok} (versions are None when not installed)."""
    py = venv_python()
    out = {"venv": venv_dir(), "exists": os.path.isfile(py), "python": py,
           "pillow": None, "playwright": None, "chromium_ok": False}
    if out["exists"]:
        probe = _probe(py)
        for k in ("pillow", "playwright", "chromium_ok"):
            if k in probe:
                out[k] = probe[k]
        for k in ("chromium_error", "probe_error"):
            if probe.get(k):
                out[k] = probe[k]
    return out


def ready(st: dict | None = None) -> bool:
    st = st if st is not None else status()
    return bool(st["exists"] and st["pillow"] and st["playwright"] and st["chromium_ok"])


def _plan(st: dict) -> list[str]:
    steps = []
    if not st["exists"]:
        steps.append("create the venv %s (python3 -m venv)" % st["venv"])
    want = {"pillow": PILLOW_PIN, "playwright": PLAYWRIGHT_PIN}
    have = {"pillow": st["pillow"], "playwright": st["playwright"]}
    pins = [pin for k, pin in want.items() if have[k] != pin.split("==")[1]]
    if pins:
        steps.append("pip install %s into the venv" % " ".join(pins))
    if not st["chromium_ok"]:
        steps.append("reuse the Playwright Chromium in ~/.cache/ms-playwright if it launches, "
                     "else download one (python -m playwright install chromium)")
    return steps


def _run(args: list[str], timeout: int = INSTALL_TIMEOUT) -> tuple[int, str]:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)
    return r.returncode, (r.stderr or r.stdout).strip()[-800:]


def ensure(confirm: bool, out=None) -> int:
    """Make the venv ready. Without confirm: print the plan as JSON and return 3 (nothing changes).

    Returns 0 when the venv is ready afterwards, 1 when a step failed.
    """
    out = out or sys.stdout
    st = status()
    steps = _plan(st)
    if not steps:
        print(json.dumps({"ok": True, "changed": False, "status": st}, indent=2), file=out)
        return 0
    if not confirm:
        print(json.dumps({"ok": False, "needsConfirm": True, "venv": st["venv"], "pins": PINS,
                          "wouldDo": steps,
                          "hint": "rerun with --yes once the owner agrees"}, indent=2), file=out)
        return EXIT_NEEDS_CONFIRM
    log = []
    root = venv_dir()
    py = venv_python(root)
    if not st["exists"]:
        os.makedirs(os.path.dirname(root), exist_ok=True)
        code, msg = _run([sys.executable, "-m", "venv", root])
        log.append({"step": "venv", "code": code, "detail": msg})
        if code != 0:
            return _fail(out, log)
    if st["pillow"] != PILLOW_PIN.split("==")[1] or st["playwright"] != PLAYWRIGHT_PIN.split("==")[1]:
        code, msg = _run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q", *PINS])
        log.append({"step": "pip install", "code": code, "detail": msg})
        if code != 0:
            return _fail(out, log)
    st = status()
    if not st["chromium_ok"]:
        code, msg = _run([py, "-m", "playwright", "install", "chromium"])
        log.append({"step": "playwright install chromium", "code": code, "detail": msg})
        st = status()
    ok = ready(st)
    print(json.dumps({"ok": ok, "changed": True, "log": log, "status": st}, indent=2), file=out)
    return 0 if ok else 1


def _fail(out, log) -> int:
    print(json.dumps({"ok": False, "changed": True, "log": log, "status": status()}, indent=2), file=out)
    return 1
