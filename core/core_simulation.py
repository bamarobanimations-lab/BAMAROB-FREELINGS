"""
Core simulation entrypoint.

- Import-safe: nothing runs at import time.
- CLI:
    --fresh                       (create new snapshot)
    --from-snapshot <file.json>   (resume from existing snapshot)
    --scenario <name>             (when --fresh)
    --population <int>            (when --fresh)
    --seed <value|auto>           (when --fresh)
    --canonical                   (when --fresh)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import sys
from typing import Optional, Dict, Any

# What tests import
SNAPSHOT_SCHEMA: Dict[str, Any] = {
    "created_utc": "ISO-8601 UTC timestamp",
    "scenario": "str",
    "population": "int",
    "seed": "str | int",
    "canonical": "bool",
}

SNAP_DIR = Path("snapshots")
SNAP_PREFIX = "freeling_snapshot_"


@dataclass(frozen=True)
class Snapshot:
    created_utc: str
    scenario: str
    population: int
    seed: str
    canonical: bool

    @classmethod
    def fresh(
        cls,
        scenario: str,
        population: int,
        seed: str,
        canonical: bool,
    ) -> "Snapshot":
        return cls(
            created_utc=datetime.now(timezone.utc).isoformat(),
            scenario=scenario,
            population=int(population),
            seed=str(seed),
            canonical=bool(canonical),
        )

    def write(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        out = directory / f"{SNAP_PREFIX}{stamp}.json"
        out.write_text(json.dumps(asdict(self), indent=2))
        return out


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    m = p.add_mutually_exclusive_group()
    m.add_argument("--fresh", action="store_true", help="Create a new snapshot")
    m.add_argument("--from-snapshot", metavar="PATH", help="Load existing snapshot")

    p.add_argument("--scenario", default="World")
    p.add_argument("--population", type=int, default=1)
    p.add_argument("--seed", default="auto")
    p.add_argument("--canonical", action="store_true")
    return p


def _run_fresh(args: argparse.Namespace) -> int:
    snap = Snapshot.fresh(
        scenario=args.scenario,
        population=args.population,
        seed=args.seed,
        canonical=args.canonical,
    )
    out = snap.write(SNAP_DIR)
    print(f"[core] Fresh init complete. Wrote snapshot: {out}", flush=True)
    # Keep this line; the loader watches for it.
    print(f"[core] Loaded snapshot: {out}", flush=True)
    return 0


def _run_from_snapshot(path: Path) -> int:
    print(f"[core] Loaded snapshot: {path}", flush=True)
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.fresh:
        return _run_fresh(args)

    if args.from_snapshot:
        snap = Path(args.from_snapshot)
        if not snap.exists():
            print(
                f"[core][ERR] Snapshot not found: {snap}", file=sys.stderr, flush=True
            )
            return 1
        return _run_from_snapshot(snap)

    print("[core] No mode provided. Doing nothing.", flush=True)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
