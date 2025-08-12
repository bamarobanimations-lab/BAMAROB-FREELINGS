from __future__ import annotations

import subprocess
from pathlib import Path


def run(cmd: list[str], cwd: Path):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return p.returncode, p.stdout + p.stderr


def test_help_load_system(project_root: Path, python_exe: str) -> None:
    rc, text = run([python_exe, "tools/load_system.py", "--help"], project_root)
    assert rc == 0
    assert "usage:" in text and "--mode" in text


def test_help_core(project_root: Path, python_exe: str) -> None:
    rc, text = run([python_exe, "core/core_simulation.py", "--help"], project_root)
    assert rc == 0
    assert "usage:" in text and "--fresh" in text
