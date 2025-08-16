# bootstrap.py (project root)
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))


def _add(p):
    if not p:
        return
    ap = os.path.abspath(p)
    norm = os.path.normcase(ap)
    if not any(os.path.normcase(x) == norm for x in sys.path):
        sys.path.insert(0, ap)


_add(PROJECT_ROOT)

# prefer lowercase modules, fallback to legacy
for cand in (
    os.path.join(PROJECT_ROOT, "modules"),
    os.path.join(PROJECT_ROOT, "MODULES"),
):
    if os.path.isdir(cand):
        _add(cand)
        break


def debug_paths(prefix="[bootstrap]"):
    print(f"{prefix} PROJECT_ROOT = {PROJECT_ROOT}")
    print(
        f"{prefix} modules dir  = {next((p for p in (os.path.join(PROJECT_ROOT,'modules'), os.path.join(PROJECT_ROOT,'MODULES')) if os.path.isdir(p)), '(not found)')}"
    )
    for i, sp in enumerate(sys.path[:8]):
        print(f"{prefix} sys.path[{i}] = {sp}")
