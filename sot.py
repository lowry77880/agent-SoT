#!/usr/bin/env python3
"""agent-SoT — agent-first Source of Truth CLI and backward-compatible library entrypoint.

Implementation lives in stdlib modules under sot_pkg/:
  - sot_pkg/core.py         : event log, hashing, replay, resolution, requirements, delta
  - sot_pkg/schema_check.py : Draft 2020-12 schema validation, store validation, MCP/event contract
  - sot_pkg/calcs_dag.py    : calc dependency DAG, binding state, inheritance, simulate
  - sot_pkg/views.py        : materialization, typed discover, renderers, compare, query
  - sot_pkg/lineage.py      : one-op provenance lineage graph
  - sot_pkg/cli.py          : argparse entrypoint (main); re-exports command modules
  - sot_pkg/cli_read.py     : read-side handlers (discover, read, query, schema, compare, delta)
  - sot_pkg/cli_write.py    : write/verify handlers (propose, bind-calc, recompute, validate, ...)
  - sot_pkg/cli_transport.py: lease/release, bundles, delta sync, context-pack, lineage, mcp
  - sot_pkg/store_init.py   : init_store() bootstrap + init command
"""
import sys

from sot_pkg import core as _core
from sot_pkg.core import *  # noqa: F401,F403
from sot_pkg.bundles import *  # noqa: F401,F403
from sot_pkg.plugins import *  # noqa: F401,F403
from sot_pkg.schema_check import *  # noqa: F401,F403
from sot_pkg.contract import *  # noqa: F401,F403
from sot_pkg.calcs_dag import *  # noqa: F401,F403
from sot_pkg.simulate import *  # noqa: F401,F403
from sot_pkg.views import *  # noqa: F401,F403
from sot_pkg.mcp_server import *  # noqa: F401,F403
from sot_pkg.mcp_resources import *  # noqa: F401,F403
from sot_pkg.sync import *  # noqa: F401,F403
from sot_pkg.lineage import *  # noqa: F401,F403
from sot_pkg.context import *  # noqa: F401,F403
from sot_pkg.mcp_http import *  # noqa: F401,F403
from sot_pkg.remote import *  # noqa: F401,F403
from sot_pkg.signing import *  # noqa: F401,F403
from sot_pkg.cli import *  # noqa: F401,F403

ROOT = _core.ROOT
LOG = _core.LOG


def set_root(path):
    """Set store root across sot_pkg.core and keep sot.ROOT / sot.LOG synchronized."""
    global ROOT, LOG
    _core.set_root(path)
    ROOT = _core.ROOT
    LOG = _core.LOG


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except OSError:
            pass
        sys.exit(0)
