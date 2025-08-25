# ASCII-only. No emojis or ANSI.
# Purpose: Lightweight test harness for THE PROJECT (Freelings).
# - Quick checks of environment and key files
# - Runs update_manifest.py (dry-run) and core/health.py
# - Outputs JSON and optional JUnit XML for CI
# - Saves a snapshot of the results with optional retention

from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
import time
from typing import Dict, Any, List, Tuple

PROJECT_ROOT_DEFAULT = r"C:\dev\freelings"
VENV_PY_REL = r".\.venv\Scripts\python.exe"


def norm(p: str) -> str:
    return os.path.normpath(p)


def run_cmd(cmd: List[str], cwd: str) -> Tuple[int, str, str]:
    try:
        proc = subprocess.Popen(
            cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        out, err = proc.communicate()
        return proc.returncode, out or "", err or ""
    except Exception as e:
        return 997, "", "EXCEPTION: " + str(e)


def check_exists(path: str) -> bool:
    return os.path.exists(path)


def write_json(path: str, payload: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=False)


def write_junit_xml(path: str, testcases: List[Dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = []
    failures = sum(1 for tc in testcases if tc.get("status") != "PASS")
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append(
        '<testsuite name="freelings_endtest1" tests="%d" failures="%d">'
        % (len(testcases), failures)
    )
    for tc in testcases:
        name = tc.get("name", "unnamed")
        dur = "%.3f" % float(tc.get("duration", 0.0))
        status = tc.get("status", "PASS")
        stdout = (
            (tc.get("stdout") or "")
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        stderr = (
            (tc.get("stderr") or "")
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        lines.append('  <testcase name="%s" time="%s">' % (name, dur))
        if status != "PASS":
            msg = tc.get("message", status)
            msg_xml = (
                msg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            )
            lines.append('    <failure message="%s"></failure>' % msg_xml)
        if stdout:
            lines.append("    <system-out>%s</system-out>" % stdout)
        if stderr:
            lines.append("    <system-err>%s</system-err>" % stderr)
        lines.append("  </testcase>")
    lines.append("</testsuite>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def run_tests(root: str, fast: bool) -> Tuple[List[Dict[str, Any]], bool]:
    results: List[Dict[str, Any]] = []
    ok_overall = True

    def record(name: str, rc: int, start: float, out: str, err: str, msg: str = ""):
        nonlocal ok_overall
        dur = time.time() - start
        status = "PASS" if rc == 0 else "FAIL"
        if rc != 0:
            ok_overall = False
        results.append(
            {
                "name": name,
                "status": status,
                "duration": dur,
                "rc": rc,
                "stdout": out,
                "stderr": err,
                "message": msg,
            }
        )

    # A) Environment checks
    start = time.time()
    venv_py = norm(os.path.join(root, VENV_PY_REL))
    files_ok = (
        check_exists(venv_py)
        and check_exists(os.path.join(root, "update_manifest.py"))
        and check_exists(os.path.join(root, r"core\health.py"))
    )
    rc = 0 if files_ok else 1
    record(
        "env.files_exist",
        rc,
        start,
        "",
        "",
        "venv_py/update_manifest.py/core/health.py existence",
    )

    if not files_ok:
        return results, False

    # B) update_manifest.py (dry-run)
    start = time.time()
    cmd = [
        venv_py,
        "update_manifest.py",
        "--root",
        root,
        "--canonical",
        "true",
        "--dry-run",
    ]
    rc, out, err = run_cmd(cmd, cwd=root)
    record("manifest.dry_run", rc, start, out, err)

    # C) health check
    start = time.time()
    health_py = norm(os.path.join(root, r"core\health.py"))
    cmd = [venv_py, health_py, "--ascii"]
    rc, out, err = run_cmd(cmd, cwd=root)
    record("health.run", rc, start, out, err)

    # D) Extra imports when not fast
    if not fast:
        start = time.time()
        cmd = [
            venv_py,
            "-c",
            "import modules.mod_snapshot as a, modules.mod_snapshot_loader as b; print('SNAP_OK')",
        ]
        rc, out, err = run_cmd(cmd, cwd=root)
        record("modules.import_snapshot", rc, start, out, err)

    return results, ok_overall


def maybe_save_snapshot(
    root: str, summary: Dict[str, Any], keep: int | None, days: int | None
) -> str | None:
    try:
        sys.path.insert(0, root)
        from modules.mod_snapshot import save_snapshot_local

        snaps_dir = os.path.join(root, "snapshots")
        payload = {"root": root, "ts": int(time.time()), "summary": summary}
        log_path = os.path.join(snaps_dir, "freelings_log.txt")
        written = save_snapshot_local(
            data=payload,
            snapshots_dir=snaps_dir,
            keep=keep,
            days=days,
            log_path=log_path,
        )
        return written
    except Exception:
        return None


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(
        description="Freelings endtest1: quick project checks and outputs."
    )
    ap.add_argument("--root", default=PROJECT_ROOT_DEFAULT, help="Project root path")
    ap.add_argument(
        "--canonical",
        default="true",
        choices=["true", "false"],
        help="Canonical flag (for reporting)",
    )
    ap.add_argument(
        "--fast", action="store_true", help="Run minimum checks (good for pre-commit)"
    )
    ap.add_argument(
        "--json",
        default=r"C:\dev\freelings\test_results\endtest1_summary.json",
        help="Path to JSON output",
    )
    ap.add_argument(
        "--junit-xml",
        default=r"C:\dev\freelings\test_results\endtest1_results.xml",
        help="Path to JUnit XML",
    )
    ap.add_argument("--no-junit", action="store_true", help="Skip writing JUnit XML")
    ap.add_argument(
        "--no-snapshot", action="store_true", help="Do not save a snapshot of results"
    )
    ap.add_argument(
        "--keep", type=int, default=None, help="Snapshot retention: keep last N"
    )
    ap.add_argument(
        "--days", type=int, default=None, help="Snapshot retention: keep last N days"
    )
    args = ap.parse_args(argv)

    root = norm(args.root)
    tests, ok = run_tests(root=root, fast=bool(args.fast))

    summary: Dict[str, Any] = {
        "project": "THE PROJECT (Freelings)",
        "root": root,
        "canonical": (args.canonical.lower() == "true"),
        "generated_epoch": int(time.time()),
        "fast": bool(args.fast),
        "results": tests,
        "pass": ok,
    }

    try:
        write_json(args.json, summary)
        print("json_written=" + args.json)
    except Exception as e:
        print("error=WRITE_JSON detail=" + str(e))

    if not args.no_junit:
        try:
            write_junit_xml(args.junit_xml, tests)
            print("junit_written=" + args.junit_xml)
        except Exception as e:
            print("error=WRITE_JUNIT detail=" + str(e))

    if not args.no_snapshot:
        snap_path = maybe_save_snapshot(root, summary, args.keep, args.days)
        if snap_path:
            print("snapshot_written=" + snap_path)
        else:
            print("snapshot_write_skipped_or_failed=True")

    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
