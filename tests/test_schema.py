from __future__ import annotations

from typing import Dict, Any

from core.core_simulation import SNAPSHOT_SCHEMA


def test_snapshot_schema_shape() -> None:
    assert isinstance(SNAPSHOT_SCHEMA, dict)
    required = {"created_utc", "scenario", "population", "seed", "canonical"}
    assert required.issubset(SNAPSHOT_SCHEMA.keys())
