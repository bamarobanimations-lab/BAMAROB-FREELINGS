# tools/version_registry.py
from __future__ import annotations
import os
import json
import time
import platform
from typing import Any, Dict, List

# You can change these if you ever want a different location
VERSIONS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "ADD-ONS", "versions"
)
VERSIONS_JSON = os.path.join(VERSIONS_DIR, "versions.json")


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime())


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _load() -> List[Dict[str, Any]]:
    if not os.path.isfile(VERSIONS_JSON):
        return []
    try:
        with open(VERSIONS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        # If the file ever gets corrupted, keep going and rebuild
        return []


def _save(items: List[Dict[str, Any]]) -> None:
    tmp = VERSIONS_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
    os.replace(tmp, VERSIONS_JSON)


def record(
    component: str, version: str, source_path: str, extra: Dict[str, Any] | None = None
) -> Dict[str, Any]:
    """
    Append a normalized version record for auditing.

    component: human-friendly name, e.g. "Freeling Snapshots Add-on"
    version:   semantic like "2.0.0" (your bl_info or __version__)
    source_path: absolute path of the file being registered
    extra: optional dict of anything else (e.g. Blender version)
    """
    _ensure_dir(VERSIONS_DIR)
    items = _load()

    payload: Dict[str, Any] = {
        "ts": _now_iso(),
        "component": component,
        "version": version,
        "source": os.path.abspath(source_path),
        "machine": platform.node(),
        "os": f"{platform.system()} {platform.release()}",
    }
    if extra:
        payload.update(extra)

    items.append(payload)
    _save(items)
    return payload
