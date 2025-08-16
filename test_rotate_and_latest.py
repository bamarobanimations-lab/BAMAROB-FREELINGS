from pathlib import Path
import time
from tools.load_system import rotate_snaps, find_latest_snapshot


def write_snap(d: Path, name: str, t: float):
    p = d / name
    p.write_text("{}", encoding="utf-8")
    p.touch(t)


def test_rotate_keeps_latest(tmp_path: Path):
    d = tmp_path / "snapshots"
    d.mkdir()
    ts = []
    for i in range(20):
        t = time.time() + i
        p = d / f"snap_{i}.json"
        p.write_text("{}", encoding="utf-8")
        p.touch(t)
        ts.append(p)
    rotate_snaps(d, keep=5)
    remaining = sorted(d.glob("*.json"))
    assert len(remaining) == 5
    # latest should be highest i
    latest = find_latest_snapshot(d)
    assert latest.name == "snap_19.json"
