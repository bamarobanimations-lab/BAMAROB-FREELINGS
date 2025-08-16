from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Tuple


def run(cmd: list[str], cwd: Path) -> Tuple[int, str, str]:
    p = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return p.returncode, p.stdout, p.stderr


def _last_snapshot(snaps_dir: Path) -> Path | None:
    snaps = sorted(snaps_dir.glob("freeling_snapshot_*.json"))
    return snaps[-1] if snaps else None


def test_core_fresh_writes_snapshot(
    project_root: Path, python_exe: str, snapshots_sandbox: Path
) -> None:
    core = project_root / "core" / "core_simulation.py"
    rc, out, err = run(
        [
            python_exe,
            str(core),
            "--fresh",
            "--scenario",
            "World",
            "--population",
            "2",
            "--canonical",
        ],
        project_root,
    )
    assert rc == 0, err
    assert "[core] Fresh init complete." in out

    snap = _last_snapshot(snapshots_sandbox)
    assert snap and snap.exists()
    data = json.loads(snap.read_text())
    assert data["scenario"] == "World"
    assert data["population"] == 2
    assert data["canonical"] is True
    assert isinstance(data["created_utc"], str) and "T" in data["created_utc"]


def test_loader_fresh_then_resume(
    project_root: Path, python_exe: str, snapshots_sandbox: Path
) -> None:
    loader = project_root / "tools" / "load_system.py"

    # Fresh
    rc, out, err = run(
        [
            python_exe,
            str(loader),
            "--mode",
            "Fresh",
            "--scenario",
            "CometAquarium",
            "--population",
            "3",
            "--canonical",
        ],
        project_root,
    )
    assert rc == 0, err
    assert "FREELINGS SYSTEM LOAD" in out
    # the core announces the snapshot path
    m = re.search(r"\[core] Loaded snapshot:\s*(.+\.json)", out)
    assert m, out
    created = Path(m.group(1))
    assert created.exists()

    # FromSnapshot (should pick up latest without extra args)
    rc, out, err = run(
        [python_exe, str(loader), "--mode", "FromSnapshot"],
        project_root,
    )
    assert rc == 0, err
    assert "Loaded snapshot" in out
