# FILE: C:\Users\bamar\Desktop\FREELINGS\MODULES\mod_snapshot.py
import os, sys, json, datetime
from typing import Dict, Any

# ---- header (path bootstrap) ----
MODULES_DIR  = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(MODULES_DIR, os.pardir))
for p in (PROJECT_ROOT, MODULES_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)
# ---------------------------------

from google.cloud import storage

def _ts() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def save_snapshot_local(data: Dict[str, Any], local_dir: str, filename: str | None = None) -> str:
    os.makedirs(local_dir, exist_ok=True)
    name = filename or f"freeling_snapshot_{_ts()}.json"
    path = os.path.join(local_dir, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[SNAPSHOT] Local save → {path}")
    return path

def upload_snapshot_to_gcs(local_file_path: str, key_path: str,
                           bucket_name: str, prefix: str = "SNAPSHOTS") -> str:
    client = storage.Client.from_service_account_json(key_path)
    bucket = client.bucket(bucket_name)
    base = os.path.basename(local_file_path)
    remote_key = f"{prefix.rstrip('/')}/{base}" if prefix else base
    blob = bucket.blob(remote_key)
    blob.content_type = "application/json"
    blob.upload_from_filename(local_file_path)
    uri = f"gs://{bucket_name}/{remote_key}"
    print(f"[SNAPSHOT] Upload → {uri}")
    return uri

def save_and_upload_snapshot(data: Dict[str, Any], local_dir: str,
                             key_path: str, bucket_name: str, prefix: str = "SNAPSHOTS") -> tuple[str, str]:
    local_path = save_snapshot_local(data, local_dir)
    gcs_uri = upload_snapshot_to_gcs(local_path, key_path, bucket_name, prefix)
    return local_path, gcs_uri
