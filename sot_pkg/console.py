"""Installed console entry point."""
import os
import sys
from pathlib import Path

from . import core


def main():
    installed_root = Path(core.REPO_ROOT)
    checkout = (installed_root / "manifest.json").is_file() or (installed_root / "fixtures" / "brenham-house" / "manifest.json").is_file()
    if not checkout and not os.environ.get("SOT_ROOT"):
        cwd = Path.cwd()
        core.set_root(str(cwd))
        for candidate in (cwd, *cwd.parents):
            if (candidate / "manifest.json").is_file() and (candidate / "events").is_dir():
                core.set_root(str(candidate))
                break
    from .cli import main as cli_main
    try:
        return cli_main()
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except OSError:
            pass
        return 0
