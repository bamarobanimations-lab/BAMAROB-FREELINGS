#!/usr/bin/env python
# freeling_snapshots_cli.py
# Fully wired CLI for Freeling snapshots:
#   list | save-upload | download-latest | prune | verify

from __future__ import annotations
import os
import sys
import argparse
import json
import datetime
import importlib
import traceback

# ── Locate project root and ensure imports ────────────────────────────────────
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def _now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _ok(m):
    print(f"[OK] {m}")


def _err(m):
    print(f"[ERR] {m}", file=sys.stderr)


# ── Bootstrap + modules ───────────────────────────────────────────────────────
def load_project_modules():
    try:
        import bootstrap

        importlib.reload(bootstrap)
    except Exception:
        _err("bootstrap.py missing or failed. Put this CLI in your FREELINGS root.")
        raise

    cfg = importlib.import_module("config")
    importlib.reload(cfg)
    ms = importlib.import_module("modules.mod_snapshot")
    importlib.reload(ms)
    ml = importlib.import_module("modules.mod_snapshot_loader")
    importlib.reload(ml)
    return cfg, ms, ml


# ── Preflight checks ──────────────────────────────────────────────────────────
def preflight(cfg) -> tuple[bool, str]:
    if not getattr(cfg, "KEY_PATH", "") or not os.path.isfile(cfg.KEY_PATH):
        return False, f"Missing key file: {getattr(cfg, 'KEY_PATH', '(unset)')}"
    if not getattr(cfg, "BUCKET_NAME", ""):
        return False, "cfg.BUCKET_NAME is empty"
    if not getattr(cfg, "GCS_PREFIX", ""):
        return False, "cfg.GCS_PREFIX is empty"
    try:
        os.makedirs(cfg.LOCAL_SNAPSHOT_DIR, exist_ok=True)
    except Exception as e:
        return False, f"cannot ensure LOCAL_SNAPSHOT_DIR: {e}"

    try:
        from google.cloud import storage  # noqa:F401
    except Exception:
        py = sys.executable
        return (
            False,
            f'google-cloud-storage not installed for this Python.\nRun:\n"{py}" -m pip install --upgrade google-cloud-storage',
        )
    return True, "ready"


# ── Helpers ───────────────────────────────────────────────────────────────────
def list_gcs_names(cfg, ml, limit: int | None = None) -> list[str]:
    names = None
    # Try loader API (support both explicit and zero-arg variants)
    try:
        names = ml.list_snapshots(cfg.KEY_PATH, cfg.BUCKET_NAME, cfg.GCS_PREFIX)
        if isinstance(names, list) and names and isinstance(names[0], (tuple, list)):
            names = [t[0] for t in names]
    except TypeError:
        try:
            names = ml.list_snapshots()
        except Exception:
            names = None
    except AttributeError:
        names = None

    if names is None:
        # Fallback: raw GCS listing
        from google.cloud import storage

        client = storage.Client.from_service_account_json(cfg.KEY_PATH)
        blobs = client.list_blobs(cfg.BUCKET_NAME, prefix=cfg.GCS_PREFIX + "/")
        names = [b.name for b in blobs if b.name.lower().endswith(".json")]
        names.sort(reverse=True)

    if limit:
        names = names[:limit]
    return names


# ── Commands ──────────────────────────────────────────────────────────────────
def cmd_verify():
    cfg, ms, ml = load_project_modules()
    ok, msg = preflight(cfg)
    if not ok:
        _err(f"preflight: {msg}")
        sys.exit(2)

    # Print config summary if provided
    if hasattr(cfg, "summary"):
        print(cfg.summary().strip())
    else:
        print(
            json.dumps(
                {
                    "PROJECT_ROOT": getattr(cfg, "PROJECT_ROOT", PROJECT_ROOT),
                    "KEY_PATH": cfg.KEY_PATH,
                    "BUCKET_NAME": cfg.BUCKET_NAME,
                    "GCS_PREFIX": cfg.GCS_PREFIX,
                    "LOCAL_SNAPSHOT_DIR": cfg.LOCAL_SNAPSHOT_DIR,
                },
                indent=2,
            )
        )

    # Quick GCS probe
    try:
        from google.cloud import storage

        client = storage.Client.from_service_account_json(cfg.KEY_PATH)
        it = client.list_blobs(cfg.BUCKET_NAME, prefix=cfg.GCS_PREFIX + "/")
        first = next(iter(it), None)
        _ok("GCS access OK. First object: " + (getattr(first, "name", "None")))
    except StopIteration:
        _ok("GCS access OK. No objects found under that prefix.")
    except Exception as e:
        _err(f"GCS access failed: {type(e).__name__}: {e}")
        sys.exit(3)


def cmd_list(limit: int | None):
    cfg, ms, ml = load_project_modules()
    ok, msg = preflight(cfg)
    if not ok:
        return _err(f"preflight: {msg}")
    names = list_gcs_names(cfg, ml, limit)
    for n in names:
        print(n)
    _ok(f"listed {len(names)} object(s)")


def cmd_save_upload(message: str | None, keep: int | None):
    cfg, ms, ml = load_project_modules()
    ok, msg = preflight(cfg)
    if not ok:
        return _err(f"preflight: {msg}")

    data = {"hello": "cloud", "tick": _now()}
    if message:
        data["message"] = message

    # Your module signature: (data, local_dir, key_path, bucket, prefix)
    local, uri = ms.save_and_upload_snapshot(
        data,
        cfg.LOCAL_SNAPSHOT_DIR,
        cfg.KEY_PATH,
        cfg.BUCKET_NAME,
        cfg.GCS_PREFIX,
    )
    _ok(f"uploaded {uri}")

    if keep is not None and hasattr(ml, "prune_snapshots"):
        try:
            deleted = ml.prune_snapshots(keep=keep)
        except TypeError:
            deleted = ml.prune_snapshots(keep)
        n = len(deleted) if hasattr(deleted, "__len__") else int(deleted or 0)
        _ok(f"pruned {n} older file(s)")


def cmd_download_latest(out_dir: str | None):
    cfg, ms, ml = load_project_modules()
    ok, msg = preflight(cfg)
    if not ok:
        return _err(f"preflight: {msg}")

    target_dir = os.path.abspath(out_dir) if out_dir else cfg.LOCAL_SNAPSHOT_DIR
    os.makedirs(target_dir, exist_ok=True)

    # Prefer loader’s helper
    try:
        path = ml.download_latest_snapshot(
            cfg.KEY_PATH, cfg.BUCKET_NAME, cfg.GCS_PREFIX, target_dir
        )
        _ok(f"downloaded: {path}")
        return
    except (AttributeError, TypeError):
        pass

    # Fallback manual download
    names = list_gcs_names(cfg, ml, limit=1)
    if not names:
        return _err("no snapshots found in GCS")
    latest = names[0]
    from google.cloud import storage

    client = storage.Client.from_service_account_json(cfg.KEY_PATH)
    bucket = client.bucket(cfg.BUCKET_NAME)
    blob = bucket.blob(latest)
    local = os.path.join(target_dir, os.path.basename(latest))
    blob.download_to_filename(local)
    _ok(f"downloaded: {local}")


def cmd_prune(keep: int):
    cfg, ms, ml = load_project_modules()
    ok, msg = preflight(cfg)
    if not ok:
        return _err(f"preflight: {msg}")
    if not hasattr(ml, "prune_snapshots"):
        return _err(
            "loader has no prune_snapshots; update modules/mod_snapshot_loader.py"
        )
    try:
        deleted = ml.prune_snapshots(keep=keep)
    except TypeError:
        deleted = ml.prune_snapshots(keep)
    n = len(deleted) if hasattr(deleted, "__len__") else int(deleted or 0)
    _ok(f"pruned {n} object(s)")


# ── Argparse / entry point ────────────────────────────────────────────────────
def main(argv=None):
    p = argparse.ArgumentParser(
        prog="freeling_snapshots_cli", description="Freeling snapshots CLI"
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s_list = sub.add_parser("list", help="List GCS snapshots")
    s_list.add_argument("--limit", type=int)

    s_su = sub.add_parser("save-upload", help="Save local JSON + upload to GCS")
    s_su.add_argument("-m", "--message")
    s_su.add_argument("--keep", type=int, help="After upload, prune to keep N newest")

    s_dl = sub.add_parser(
        "download-latest", help="Download newest snapshot to local dir"
    )
    s_dl.add_argument(
        "--out", help="Output dir (defaults to config.LOCAL_SNAPSHOT_DIR)"
    )

    s_pr = sub.add_parser("prune", help="Delete older snapshots; keep N newest")
    s_pr.add_argument("--keep", type=int, required=True)

    sub.add_parser("verify", help="Check config + libs + GCS access")

    args = p.parse_args(argv)
    try:
        if args.cmd == "list":
            cmd_list(args.limit)
        elif args.cmd == "save-upload":
            cmd_save_upload(args.message, args.keep)
        elif args.cmd == "download-latest":
            cmd_download_latest(args.out)
        elif args.cmd == "prune":
            cmd_prune(args.keep)
        elif args.cmd == "verify":
            cmd_verify()
    except SystemExit:
        raise
    except Exception as e:
        _err(f"{type(e).__name__}: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
