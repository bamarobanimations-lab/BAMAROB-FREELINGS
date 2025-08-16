from core.core_simulation import SNAPSHOT_SCHEMA
from jsonschema import validate, ValidationError


def test_snapshot_schema_valid():
    payload = {
        "schema_version": "1",
        "scenario": "X",
        "population": 3,
        "seed": "auto",
        "canonical": True,
        "created_utc": "2025-01-01T00:00:00Z",
    }
    validate(payload, SNAPSHOT_SCHEMA)


def test_snapshot_schema_invalid_version():
    bad = {
        "schema_version": "2",
        "scenario": "X",
        "population": 3,
        "canonical": True,
        "created_utc": "x",
    }
    try:
        validate(bad, SNAPSHOT_SCHEMA)
        assert False, "should fail"
    except ValidationError:
        pass
