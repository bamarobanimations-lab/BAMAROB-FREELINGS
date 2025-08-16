"""
Project loader used by PowerShell wrapper/alias.

- Import-safe helpers (find_latest_snapshot, rotate_snaps, write_manifest)
- CLI dispatch is only in main(), guarded.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Iterable, List, Dict, Any
import argparse
import json
import re
import subprocess
import sys


ROOT = Path.cwd()
CORE = ROOT / "core"
SNAP_DIR = ROOT / "snapshots"
MANIFEST = ROOT / "manifest.json"

_SNAP_RE = re.compile(r"freeling_snapshot_\d{8}_\d{6}\.json$", re.IGNORECASE)


# ------------ helpers (import-safe) ------------ #


def iter_snapshots(directory: Path) -> Iterable[Path]:
    if not directory.exists():
        return []
    return (p for p in directory.glob("*.json") if _SNAP_RE.search(p.name))


def find_latest_snapshot(directory: Path) -> Optional[Path]:
    snaps = sorted(
        iter_snapshots(directory), key=lambda p: p.stat().st_mtime, reverse=True
    )
    return snaps[0] if snaps else None


def rotate_snaps(directory: Path, keep: int = 10) -> List[Path]:
    """Keep newest `keep` snapshots, delete the rest. Returns list of removed paths."""
    snaps = sorted(
        iter_snapshots(directory), key=lambda p: p.stat().st_mtime, reverse=True
    )
    removed: List[Path] = []
    for p in snaps[keep:]:
        try:
            p.unlink(missing_ok=True)
            removed.append(p)
        except OSError:
            pass
    return removed


def write_manifest(obj: Dict[str, Any]) -> None:
    MANIFEST.write_text(json.dumps(obj, indent=2))


# ------------ CLI (guarded) ------------ #


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["FromSnapshot", "Fresh"], required=True)
    p.add_argument("--scenario", default="World")
    p.add_argument("--population", type=int, default=1)
    p.add_argument("--seed", default="auto")
    p.add_argument("--canonical", action="store_true")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    args = _build_parser().parse_args(argv)

    # Minimal GO checks
    ok_root = ROOT.exists()
    ok_core = CORE.exists() and (CORE / "core_simulation.py").exists()
    SNAP_DIR.mkdir(parents=True, exist_ok=True)

    print("=== FREELINGS SYSTEM LOAD ===")
    print(f"Root: {ROOT}")
    print(
        f"Mode: {args.mode} | Scenario: {args.scenario} | Pop: {args.population} "
        f"| Seed: {args.seed} | Canonical: {args.canonical}",
        flush=True,
    )
    if not (ok_root and ok_core):
        print("[NO-GO] Project root/core missing. Fix and re-run.", flush=True)
        return 2

    # write manifest early
    manifest = {
        "last_boot": None,  # set by core
        "mode": args.mode,
        "scenario": args.scenario,
        "population": args.population,
        "seed": args.seed,
        "canonical": args.canonical,
        "last_snapshot": None,
    }
    write_manifest(manifest)

    core_entry = CORE / "core_simulation.py"

    # Build command for core
    cmd: list[str] = [sys.executable, str(core_entry)]
    snapshot_for_manifest: Optional[Path] = None

    if args.mode == "FromSnapshot":
        snap = find_latest_snapshot(SNAP_DIR)
        if snap is None:
            print("[WARN] No snapshots found; falling back to Fresh init.")
            args.mode = "Fresh"
        else:
            snapshot_for_manifest = snap
            cmd += ["--from-snapshot", str(snap)]

    if args.mode == "Fresh":
        cmd += [
            "--fresh",
            "--scenario",
            args.scenario,
            "--population",
            str(args.population),
        ]
        if args.canonical:
            cmd.append("--canonical")
        if args.seed and str(args.seed).lower() != "auto":
            cmd += ["--seed", str(args.seed)]

    print(">>> Launching core:")
    print(" ".join(cmd), flush=True)

    rc = subprocess.run(cmd, check=False).returncode

    # Update manifest with whatever we used/decided
    manifest["last_snapshot"] = (
        str(snapshot_for_manifest) if snapshot_for_manifest else None
    )
    write_manifest(manifest)

    return rc


if __name__ == "__main__":
    raise SystemExit(main())
