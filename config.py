# config.py (project root)
import os

PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))

BUCKET_NAME  = "freeling-core-data"
GCS_PREFIX   = "SNAPSHOTS"  # no leading slash
KEY_PATH     = os.path.join(PROJECT_ROOT, "cloud", "freeling-core-key.json")

LOCAL_SNAPSHOT_DIR = os.path.join(PROJECT_ROOT, "SNAPSHOTS")
DEFAULT_KEEP = 10

def gcs_client():
    from google.cloud import storage
    return storage.Client.from_service_account_json(KEY_PATH)

def ensure_dirs():
    os.makedirs(LOCAL_SNAPSHOT_DIR, exist_ok=True)

def summary():
    return (
        f"PROJECT_ROOT={PROJECT_ROOT}\n"
        f"BUCKET_NAME={BUCKET_NAME}\n"
        f"GCS_PREFIX={GCS_PREFIX}\n"
        f"KEY_PATH={KEY_PATH}\n"
        f"LOCAL_SNAPSHOT_DIR={LOCAL_SNAPSHOT_DIR}\n"
        f"DEFAULT_KEEP={DEFAULT_KEEP}\n"
    )
