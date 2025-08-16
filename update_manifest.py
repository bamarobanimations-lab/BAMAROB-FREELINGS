# update_manifest.py  — pure Python version
from pathlib import Path
import json
import datetime

proj = Path(r"C:\Users\bamar\Desktop\FREELINGS")
manifest_path = proj / "project_manifest.json"


def list_files(folder):
    p = proj / folder
    return (
        [f"{folder}/{f.name}" for f in p.iterdir() if f.is_file()] if p.exists() else []
    )


def list_snapshots():
    p = proj / "snapshots"
    if not p.exists():
        return []
    snaps = sorted(
        [f for f in p.iterdir() if f.is_file()],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    return [f"snapshots/{f.name}" for f in snaps]


def list_addons():
    p = proj / "add-ons"
    if not p.exists():
        return []
    out = []
    for f in p.rglob("*.py"):
        rel = f.relative_to(proj).as_posix()
        out.append(rel)
    return out


manifest = {
    "name": "freeling_core",
    "version": datetime.datetime.now().strftime("%Y.%m.%d-%H%M"),
    "last_updated": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    "structure": {
        "core": list_files("core"),
        "modules": list_files("modules"),
        "tests": list_files("tests"),
        "utils": list_files("utils"),
        "snapshots": list_snapshots(),
        "blender": list_files("blender"),
        "experiments": list_files("experiments"),
        "add-ons": list_addons(),
    },
    "links": {
        "snapshot_providers": [
            "add-ons/freeling_snapshots_addon.py",
            "add-ons/versions/freeling_snapshots_addon_v2.0.0.py",
        ],
        "snapshot_consumers": [
            "modules/mod_snapshot.py",
            "modules/mod_save_snapshot.py",
            "modules/mod_snapshot_loader.py",
            "core/core_loader.py",
        ],
        "blender_integration": [
            "blender/FREELINGS.blend",
            "add-ons/freeling_snapshots_addon.py",
            "add-ons/versions/freeling_snapshots_addon_v2.0.0.py",
        ],
    },
}

manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(f"Updated manifest at {manifest_path}")
