import os
import sys

# ---- header (path bootstrap) ----
MODULES_DIR  = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(MODULES_DIR, os.pardir))
for p in (PROJECT_ROOT, MODULES_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)
# ---------------------------------

from google.cloud import storage

def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def download_latest_snapshot(key_path: str,
                             bucket_name: str,
                             prefix: str = "SNAPSHOTS",
                             download_dir: str = "SNAPSHOTS",
                             file_suffix: str = ".json") -> str:
    """
    List gs://{bucket_name}/{prefix} for *.json, download the newest to download_dir, return local path.
    """
    _ensure_dir(download_dir)

    client = storage.Client.from_service_account_json(key_path)
    bucket = client.bucket(bucket_name)

    blobs = list(client.list_blobs(bucket, prefix=prefix or None))
    json_blobs = [b for b in blobs if b.name.lower().endswith(file_suffix)]
    if not json_blobs:
        raise FileNotFoundError(f"No JSON snapshots under gs://{bucket_name}/{prefix or ''}")

    latest = sorted(json_blobs, key=lambda b: b.updated, reverse=True)[0]
    local_name = os.path.basename(latest.name)
    local_path = os.path.join(download_dir, local_name)
    latest.download_to_filename(local_path)
    print(f"[SNAPSHOT] Downloaded → {local_path} (from gs://{bucket_name}/{latest.name})")
    return local_path
