# core/health.py — ASCII-only
from pathlib import Path
import json, sys, platform

ROOT = Path(__file__).resolve().parents[1]
errors, warns = [], []


def req(path: Path, name: str):
    if not path.exists():
        errors.append(f"Missing {name}: {path}")
    return path


def main():
    print("== FREELINGS HEALTH CHECK ==")
    print(f"Project root: {ROOT}")
    print(f"Python: {sys.executable}  ({platform.python_version()})")

    # required
    for d in ["core", "modules", "snapshots", "add-ons"]:
        req(ROOT / d, f"{d}/")

    # optional
    for d in ["blender", "experiments", "tests", "utils"]:
        p = ROOT / d
        if not p.exists():
            warns.append(f"Optional missing: {d}/")

    vpath = ROOT / "versions.json"
    if vpath.exists():
        try:
            vs = json.loads(vpath.read_text(encoding="utf-8"))
            bp = vs.get("blender_python")
            if bp and not Path(bp).exists():
                warns.append(f"versions.json blender_python path not found: {bp}")
        except Exception as e:
            warns.append(f"versions.json unreadable: {e}")

    m = ROOT / "project_manifest.json"
    if not m.exists():
        warns.append("project_manifest.json not found (run update_manifest)")

    if warns:
        print("-- WARNINGS --")
        for w in warns:
            print("* " + w)
    if errors:
        print("-- ERRORS --")
        for e in errors:
            print("* " + e)
        sys.exit(1)

    print("Health: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
