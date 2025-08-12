from __future__ import annotations

import json
import time
from pathlib import Path

from tools.load_system import find_latest_snapshot, rotate_snaps


def _write_fake_snap(p: Path, payload: dict) -> None:
    p.write_text(json.dumps(payload))


def test_find_latest_and_rotate(snapshots_sandbox: Path) -> None:
    # Create three fake snapshots with different mtimes
    a = snapshots_sandbox / "freeling_snapshot_20000101_000001.json"
    b = snapshots_sandbox / "freeling_snapshot_20000101_000002.json"
    c = snapshots_sandbox / "freeling_snapshot_20000101_000003.json"
    for i, fp in enumerate([a, b, c]):
        _write_fake_snap(fp, {"i": i})
        # ensure strictly increasing mtime
        time.sleep(0.01)

    latest = find_latest_snapshot(snapshots_sandbox)
    assert latest and latest.name.endswith("_000003.json")

    removed = rotate_snaps(snapshots_sandbox, keep=1)
    assert set(x.name for x in removed) == {a.name, b.name}
    assert (snapshots_sandbox / c.name).exists()
