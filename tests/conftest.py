from __future__ import annotations

import os
import shutil
import sys
import time
from pathlib import Path
from typing import Iterator

import pytest


# ---- Make the repo importable as packages "core" and "tools"
@pytest.fixture(scope="session")
def project_root() -> Path:
    # tests/.. -> repo root
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
def _add_repo_to_syspath(project_root: Path) -> None:
    root_str = str(project_root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


@pytest.fixture(scope="session")
def python_exe() -> str:
    # use the venv python that runs pytest
    return sys.executable


# ---- Give every test a clean snapshots/ directory and put the user’s aside safely
@pytest.fixture()
def snapshots_sandbox(project_root: Path) -> Iterator[Path]:
    snaps = project_root / "snapshots"
    bak = project_root / f"__snapshots_bak_{int(time.time())}"
    # Move user snapshots out of the way (if any)
    if snaps.exists():
        snaps.rename(bak)
    snaps.mkdir(parents=True, exist_ok=True)
    try:
        yield snaps
    finally:
        # cleanup any snapshots we created
        if snaps.exists():
            shutil.rmtree(snaps, ignore_errors=True)
        # restore user snapshots
        if bak.exists():
            bak.rename(project_root / "snapshots")
