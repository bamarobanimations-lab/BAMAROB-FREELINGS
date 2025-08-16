import argparse
import subprocess
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--from-snapshot")
ap.add_argument("--fresh", action="store_true")
ap.add_argument("--scenario", default="World")
ap.add_argument("--population", type=int, default=10)
ap.add_argument("--seed", default="auto")
ap.add_argument("--canonical", action="store_true")
args = ap.parse_args()

entry = Path(__file__).with_name("core_simulation.py")
cmd = [sys.executable, str(entry)]
if args.fresh:
    cmd += [
        "--fresh",
        "--scenario",
        args.scenario,
        "--population",
        str(args.population),
    ]
    if args.seed and args.seed != "auto":
        cmd += ["--seed", args.seed]
if args.from_snapshot:
    cmd += ["--from-snapshot", args.from_snapshot]
if args.canonical:
    cmd += ["--canonical"]

sys.exit(subprocess.run(cmd, check=False).returncode)
