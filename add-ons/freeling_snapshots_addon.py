# ───────────────────────── Imports (PEP 8 / E402-compliant) ─────────────────────────
import datetime
import importlib
import json
import os
import sys
import threading
import traceback

import bpy

# ───────────────────────── Add-on metadata ─────────────────────────
bl_info = {
    "name": "Freeling Core: Snapshots",
    "author": "Rob + GPT-5 Thinking",
    "version": (2, 1, 0),
    "blender": (4, 3, 0),
    "location": "3D View > N-panel > Freeling Core > Snapshots",
    "description": "Save+upload, download latest, prune, and inspect Freeling snapshots (GCS).",
    "category": "System",
}

__version__ = "2.1.0"


# ───────────────────────── Project Root / Imports ──────────────────────────
def _find_root() -> str | None:
    env = os.environ.get("FREELING_PROJECT_ROOT", "").strip()
    if env and os.path.isfile(os.path.join(env, "bootstrap.py")):
        return env
    try:
        blend = os.path.abspath(bpy.path.abspath("//"))
        if blend and os.path.isfile(os.path.join(blend, "bootstrap.py")):
            return blend
    except Exception:
        pass
    known = r"C:\Users\bamar\Desktop\FREELINGS"
    if os.path.isfile(os.path.join(known, "bootstrap.py")):
        return known
    cur = os.path.abspath(os.path.dirname(__file__))
    for _ in range(6):
        if os.path.isfile(os.path.join(cur, "bootstrap.py")):
            return cur
        nxt = os.path.abspath(os.path.join(cur, os.pardir))
        if nxt == cur:
            break
        cur = nxt
    return None


_PROJECT_ROOT = _find_root()
_IMPORT_ERR: str | None = None


def _ensure_paths():
    if not _PROJECT_ROOT:
        raise RuntimeError(
            "Project root not found. Set FREELING_PROJECT_ROOT or place bootstrap.py "
            "next to your .blend or in a parent folder."
        )
    if _PROJECT_ROOT not in sys.path:
        sys.path.insert(0, _PROJECT_ROOT)
    import bootstrap  # intentionally imported here (after sys.path change)

    importlib.reload(bootstrap)
    return bootstrap


def _load_modules():
    """Import/refresh config + modules each time so edits take effect."""
    _ensure_paths()
    cfg = importlib.import_module("config")
    importlib.reload(cfg)
    m_snap = importlib.import_module("modules.mod_snapshot")
    importlib.reload(m_snap)
    m_load = importlib.import_module("modules.mod_snapshot_loader")
    importlib.reload(m_load)
    return cfg, m_snap, m_load


def _run_in_thread(op, fn, *a, **kw):
    def go():
        try:
            msg = fn(*a, **kw)
            if msg:
                op.finish_message = str(msg)
        except Exception as ex:
            print("=== Freeling Add-on Error ===")
            traceback.print_exception(type(ex), ex, ex.__traceback__)
            op.error_message = f"{type(ex).__name__}: {ex}"
        finally:
            op.done = True

    threading.Thread(target=go, daemon=True).start()


_info_cache = {"count": None, "latest": None, "latest_time": None}


# ─────────────── Version registry hook (writes versions.json) ──────────────
def _record_addon_version():
    try:
        _ensure_paths()
        from tools import version_registry as vr  # project-root import

        vr.record(
            component="Freeling Snapshots Add-on",
            version=__version__,
            source_path=__file__,
            extra={"blender": bpy.app.version_string, "project_root": _PROJECT_ROOT},
        )
    except Exception:
        # Never interrupt the UI if logging fails
        pass


def _versions_dir():
    # where tools/version_registry.py writes to by default
    return os.path.join(_PROJECT_ROOT or "", "ADD-ONS", "versions")


def _versions_json_path():
    return os.path.join(_versions_dir(), "versions.json")


# ────────────────────── View3D-safe operator scheduling ────────────────────
def _find_view3d_context():
    wm = bpy.context.window_manager
    if wm is None:
        return None
    for window in wm.windows:
        screen = window.screen
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for region in area.regions:
                    if region.type == "WINDOW":
                        return {
                            "window": window,
                            "screen": screen,
                            "area": area,
                            "region": region,
                        }
    return None


def _run_in_view3d_next_tick(callable_noargs):
    def _cb():
        ctx_override = _find_view3d_context()
        if ctx_override is None:
            return 0.1  # try again soon
        try:
            with bpy.context.temp_override(**ctx_override):
                callable_noargs()
        except Exception:
            traceback.print_exc()
        return None  # stop timer

    bpy.app.timers.register(_cb, first_interval=0.0)


class _View3DPoll:
    @classmethod
    def poll(cls, ctx):
        return (
            (ctx is not None)
            and (ctx.window is not None)
            and (ctx.area is not None)
            and (ctx.area.type == "VIEW_3D")
        )


# ──────────────────────────── Preflight & Helpers ──────────────────────────
def _has_google():
    try:
        import google.cloud.storage  # noqa: F401  (optional dependency)

        return True
    except Exception:
        return False


def _preflight(cfg):
    if not getattr(cfg, "KEY_PATH", "") or not os.path.isfile(cfg.KEY_PATH):
        return (False, "Key file not found at cfg.KEY_PATH.")
    if not getattr(cfg, "BUCKET_NAME", ""):
        return (False, "cfg.BUCKET_NAME is empty.")
    if not getattr(cfg, "GCS_PREFIX", ""):
        return (False, "cfg.GCS_PREFIX is empty.")
    try:
        os.makedirs(
            getattr(
                cfg, "LOCAL_SNAPSHOT_DIR", os.path.join(_PROJECT_ROOT, "SNAPSHOTS")
            ),
            exist_ok=True,
        )
    except Exception as e:
        return (False, f"Cannot ensure LOCAL_SNAPSHOT_DIR: {e}")
    if not _has_google():
        py = sys.executable
        return (
            False,
            f'google-cloud-storage not installed for Blender Python.\nRun:\n"{py}" -m pip install --upgrade google-cloud-storage',
        )
    return (True, "OK")


def _list_snapshots_fallback(cfg):
    client = cfg.gcs_client()
    bucket = client.bucket(cfg.BUCKET_NAME)
    blobs = list(client.list_blobs(bucket_or_name=bucket, prefix=cfg.GCS_PREFIX + "/"))
    blobs = [b for b in blobs if b.name.lower().endswith(".json")]
    blobs_sorted = sorted(
        blobs, key=lambda x: x.updated or datetime.datetime.min, reverse=True
    )
    return [b.name for b in blobs_sorted], blobs_sorted


def _open_in_explorer(path):
    try:
        if os.name == "nt":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            import subprocess

            subprocess.Popen(
                ["xdg-open" if sys.platform.startswith("linux") else "open", path]
            )
        return True
    except Exception:
        return False


# ───────────────────────────── Operators ───────────────────────────────────
class FREELINGCORE_OT_reload(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.reload"
    bl_label = "Reload Project Code"
    bl_description = "Reload bootstrap/config/modules without restarting Blender"

    def execute(self, ctx):
        global _IMPORT_ERR
        try:
            _load_modules()
            _IMPORT_ERR = None
            _record_addon_version()  # log after successful reload
            self.report({"INFO"}, "Freeling project reloaded.")
            return {"FINISHED"}
        except Exception as e:
            _IMPORT_ERR = f"{type(e).__name__}: {e}"
            self.report({"ERROR"}, "Reload failed (see console).")
            print(_IMPORT_ERR)
            return {"CANCELLED"}


class FREELINGCORE_OT_open_project(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.open_project"
    bl_label = "Open Project Folder"
    bl_description = "Open project root in Explorer/Finder"

    def execute(self, ctx):
        try:
            _ensure_paths()
            if not _open_in_explorer(_PROJECT_ROOT):
                raise RuntimeError("Could not open file browser.")
            return {"FINISHED"}
        except Exception as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}


class FREELINGCORE_OT_open_local(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.open_local"
    bl_label = "Open Local Snapshots"
    bl_description = "Open local snapshots directory"

    def execute(self, ctx):
        try:
            cfg, *_ = _load_modules()
            os.makedirs(cfg.LOCAL_SNAPSHOT_DIR, exist_ok=True)
            if not _open_in_explorer(cfg.LOCAL_SNAPSHOT_DIR):
                raise RuntimeError("Could not open file browser.")
            return {"FINISHED"}
        except Exception as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}


class FREELINGCORE_OT_open_versions(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.open_versions"
    bl_label = "Open Log Folder"
    bl_description = "Open the versions log folder (ADD-ONS/versions)"

    def execute(self, ctx):
        try:
            path = _versions_dir()
            os.makedirs(path, exist_ok=True)
            if not _open_in_explorer(path):
                raise RuntimeError("Could not open file browser.")
            return {"FINISHED"}
        except Exception as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}


class FREELINGCORE_OT_show_versions(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.show_versions"
    bl_label = "Show Recent"
    bl_description = "Show the most recent version log entries"

    limit: bpy.props.IntProperty(name="Limit", default=5, min=1, max=50)

    def execute(self, ctx):
        p = _versions_json_path()
        try:
            if not os.path.isfile(p):
                self.report({"WARNING"}, "No versions.json found yet.")
                return {"CANCELLED"}
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            entries = data if isinstance(data, list) else data.get("entries", [])
            if not entries:
                self.report({"WARNING"}, "Version log is empty.")
                return {"CANCELLED"}
            recent = entries[-self.limit :]
            print(
                "\n=== Freeling Version Log (latest {} of {}) ===".format(
                    len(recent), len(entries)
                )
            )
            for e in recent:
                t = e.get("timestamp") or ""
                comp = e.get("component") or "unknown"
                ver = e.get("version") or "?"
                src = e.get("source_path") or ""
                print(f"- [{t}] {comp} v{ver}  ({src})")
            one_line = "; ".join(
                f"{e.get('component','?')} v{e.get('version','?')}" for e in recent
            )
            self.report({"INFO"}, f"Recent: {one_line}")
            return {"FINISHED"}
        except Exception as e:
            self.report({"ERROR"}, f"Failed to read log: {e}")
            return {"CANCELLED"}


class FREELINGCORE_OT_save_upload(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.save_upload"
    bl_label = "Save + Upload"
    bl_description = "Save a snapshot locally and upload to GCS"
    prune_after: bpy.props.BoolProperty(name="Prune after upload", default=False)
    keep: bpy.props.IntProperty(name="Keep", default=10, min=1, max=999)

    done: bool = False
    error_message: str | None = None
    finish_message: str | None = None

    def execute(self, ctx):
        self.done = False
        self.error_message = None
        self.finish_message = None

        def job():
            cfg, m_snap, m_load = _load_modules()
            ok, msg = _preflight(cfg)
            if not ok:
                return f"Preflight: {msg}"

            data = {"hello": "cloud", "tick": 1}

            # Old explicit signature — matches your modules
            local, uri = m_snap.save_and_upload_snapshot(
                data,
                cfg.LOCAL_SNAPSHOT_DIR,
                cfg.KEY_PATH,
                cfg.BUCKET_NAME,
                cfg.GCS_PREFIX,
            )

            if self.prune_after and hasattr(m_load, "prune_snapshots"):
                try:
                    _ = m_load.prune_snapshots(keep=self.keep)
                except TypeError:
                    _ = m_load.prune_snapshots(self.keep)

            _run_in_view3d_next_tick(
                lambda: bpy.ops.freelingcore.refresh_info("INVOKE_DEFAULT")
            )
            return f"Uploaded: {uri}"

        _run_in_thread(self, job)
        ctx.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, ctx, evt):
        if not self.done:
            return {"RUNNING_MODAL"}
        if self.error_message:
            self.report({"ERROR"}, self.error_message)
            return {"CANCELLED"}
        self.report({"INFO"}, self.finish_message or "Save+Upload complete.")
        return {"FINISHED"}


class FREELINGCORE_OT_download_latest(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.download_latest"
    bl_label = "Download Latest"
    bl_description = "Download newest snapshot from GCS to local cache"

    done: bool = False
    error_message: str | None = None
    finish_message: str | None = None

    def execute(self, ctx):
        self.done = False
        self.error_message = None
        self.finish_message = None

        def job():
            cfg, _m_snap, m_load = _load_modules()
            ok, msg = _preflight(cfg)
            if not ok:
                return f"Preflight: {msg}"

            if hasattr(m_load, "download_latest_snapshot"):
                path = m_load.download_latest_snapshot(
                    cfg.KEY_PATH,
                    cfg.BUCKET_NAME,
                    cfg.GCS_PREFIX,
                    cfg.LOCAL_SNAPSHOT_DIR,
                )
                _run_in_view3d_next_tick(
                    lambda: bpy.ops.freelingcore.refresh_info("INVOKE_DEFAULT")
                )
                return f"Downloaded: {path}"

            # Fallback
            names, _ = _list_snapshots_fallback(cfg)
            if not names:
                return "No snapshots found in GCS."
            latest_name = names[0]
            client = cfg.gcs_client()
            bucket = client.bucket(cfg.BUCKET_NAME)
            blob = bucket.blob(latest_name)
            os.makedirs(cfg.LOCAL_SNAPSHOT_DIR, exist_ok=True)
            local = os.path.join(cfg.LOCAL_SNAPSHOT_DIR, os.path.basename(latest_name))
            blob.download_to_filename(local)
            _run_in_view3d_next_tick(
                lambda: bpy.ops.freelingcore.refresh_info("INVOKE_DEFAULT")
            )
            return f"Downloaded: {local}"

        _run_in_thread(self, job)
        ctx.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, ctx, evt):
        if not self.done:
            return {"RUNNING_MODAL"}
        if self.error_message:
            self.report({"ERROR"}, self.error_message)
            return {"CANCELLED"}
        self.report({"INFO"}, self.finish_message or "Download complete.")
        return {"FINISHED"}


class FREELINGCORE_OT_prune(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.prune"
    bl_label = "Prune"
    bl_description = "Delete older snapshots in GCS, keep N newest"
    keep: bpy.props.IntProperty(name="Keep", default=10, min=1, max=999)

    done: bool = False
    error_message: str | None = None
    finish_message: str | None = None

    def execute(self, ctx):
        self.done = False
        self.error_message = None
        self.finish_message = None

        def job():
            cfg, _m_snap, m_load = _load_modules()
            ok, msg = _preflight(cfg)
            if not ok:
                return f"Preflight: {msg}"

            if not hasattr(m_load, "prune_snapshots"):
                return "Prune skipped (function missing)."
            try:
                deleted = m_load.prune_snapshots(keep=self.keep)
            except TypeError:
                deleted = m_load.prune_snapshots(self.keep)

            _run_in_view3d_next_tick(
                lambda: bpy.ops.freelingcore.refresh_info("INVOKE_DEFAULT")
            )
            n = len(deleted) if hasattr(deleted, "__len__") else (deleted or 0)
            return f"Pruned {n} object(s)."

        _run_in_thread(self, job)
        ctx.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, ctx, evt):
        if not self.done:
            return {"RUNNING_MODAL"}
        if self.error_message:
            self.report({"ERROR"}, self.error_message)
            return {"CANCELLED"}
        self.report({"INFO"}, self.finish_message or "Prune complete.")
        return {"FINISHED"}


class FREELINGCORE_OT_refresh_info(_View3DPoll, bpy.types.Operator):
    bl_idname = "freelingcore.refresh_info"
    bl_label = "Refresh Info"
    bl_description = "Fetch snapshot count and latest file/time from GCS"

    done: bool = False
    error_message: str | None = None
    finish_message: str | None = None

    def execute(self, ctx):
        self.done = False
        self.error_message = None
        self.finish_message = None

        def job():
            cfg, _m_snap, m_load = _load_modules()
            ok, msg = _preflight(cfg)
            if not ok:
                return f"Preflight: {msg}"

            try:
                if hasattr(m_load, "list_snapshots"):
                    names = m_load.list_snapshots()
                    if isinstance(names, tuple):
                        names = names[0]
                    names = [n for n in names if n.lower().endswith(".json")]
                    latest = names[0] if names else None
                    latest_time = None
                else:
                    names, blobs = _list_snapshots_fallback(cfg)
                    latest = names[0] if names else None
                    latest_time = (
                        blobs[0].updated.isoformat(sep=" ", timespec="seconds")
                        if names
                        else None
                    )
            except Exception:
                names, blobs = _list_snapshots_fallback(cfg)
                latest = names[0] if names else None
                latest_time = (
                    blobs[0].updated.isoformat(sep=" ", timespec="seconds")
                    if names
                    else None
                )

            _info_cache["count"] = len(names)
            _info_cache["latest"] = latest
            _info_cache["latest_time"] = latest_time

            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    if area.type == "VIEW_3D":
                        area.tag_redraw()

            return "Info updated."

        _run_in_thread(self, job)
        ctx.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, ctx, evt):
        if not self.done:
            return {"RUNNING_MODAL"}
        if self.error_message:
            self.report({"ERROR"}, self.error_message)
            return {"CANCELLED"}
        self.report({"INFO"}, self.finish_message or "Info updated.")
        return {"FINISHED"}


# ──────────────────────────────── UI ───────────────────────────────────────
class FREELINGCORE_PT_snapshots(bpy.types.Panel):
    bl_label = "Snapshots"
    bl_idname = "FREELINGCORE_PT_snapshots"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Freeling Core"

    @classmethod
    def poll(cls, ctx):
        return True

    def draw(self, ctx):
        layout = self.layout

        row = layout.row(align=True)
        row.operator("freelingcore.reload", icon="FILE_REFRESH")
        row.operator("freelingcore.refresh_info", text="", icon="INFO")

        tools = layout.row(align=True)
        tools.operator("freelingcore.open_project", text="", icon="FILE_FOLDER")
        tools.operator("freelingcore.open_local", text="", icon="FILEBROWSER")

        if _IMPORT_ERR:
            box = layout.box()
            box.label(text="Import error", icon="ERROR")
            box.label(text=f"Guessed root: {_PROJECT_ROOT or '(unknown)'}")
            box.label(text=_IMPORT_ERR, icon="INFO")
            return

        info = layout.box()
        c = _info_cache.get("count")
        latest = _info_cache.get("latest")
        ltime = _info_cache.get("latest_time")
        info.label(text=f"GCS Count: {c if c is not None else '-'}")
        info.label(text=f"Latest: {latest if latest else '-'}")
        info.label(text=f"Updated: {ltime if ltime else '-'}")

        # Version Log mini-controls
        vrow = info.row(align=True)
        vrow.operator(
            "freelingcore.open_versions", text="Open Log Folder", icon="FILE_FOLDER"
        )
        vrow.operator("freelingcore.show_versions", text="Show Recent", icon="INFO")

        col = layout.column(align=True)
        op = col.operator("freelingcore.save_upload", icon="EXPORT")
        op.prune_after = False

        row = col.row(align=True)
        op2 = row.operator(
            "freelingcore.save_upload", text="Save+Upload & Prune", icon="EXPORT"
        )
        op2.prune_after = True
        row.prop(op2, "keep", text="Keep")

        layout.separator()

        row = layout.row(align=True)
        row.operator("freelingcore.download_latest", icon="IMPORT")
        row.operator("freelingcore.prune", icon="TRASH")


# ───────────────────────── Registration ────────────────────────────────────
classes = (
    FREELINGCORE_OT_reload,
    FREELINGCORE_OT_open_project,
    FREELINGCORE_OT_open_local,
    FREELINGCORE_OT_open_versions,
    FREELINGCORE_OT_show_versions,
    FREELINGCORE_OT_save_upload,
    FREELINGCORE_OT_download_latest,
    FREELINGCORE_OT_prune,
    FREELINGCORE_OT_refresh_info,
    FREELINGCORE_PT_snapshots,
)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    _record_addon_version()  # log when enabled/registered


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)


if __name__ == "__main__":
    register()
