# freeling_auto_detect.py
from pathlib import Path
import json
import glob
import shutil


def get_blender_python():
    base = Path(r"C:\Program Files\Blender Foundation")
    # Find all ...\Blender X.Y\X.Y\python\bin\python.exe
    matches = glob.glob(
        str(base / r"Blender *" / "*" / "python" / "bin" / "python.exe")
    )
    if not matches:
        return None
    # Sort by version path text descending; good enough for X.Y, X.Y.Z patterns
    matches.sort(reverse=True)
    return matches[0].replace("\\", "/")


def get_config_python(config_path="versions.json"):
    p = Path(config_path)
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            v = data.get("blender_python")
            if v and Path(v).exists():
                return v
        except Exception:
            pass
    return None


def resolve_python():
    # 1) versions.json override (project-controlled)
    v = get_config_python()
    if v:
        return v
    # 2) Latest installed Blender python
    v = get_blender_python()
    if v:
        return v
    # 3) Fallback: system python if available
    for cand in ["python.exe", r"C:\Python311\python.exe"]:
        if shutil.which(cand):
            return cand
    return None
