"""Run the paper's manifest-aware IRENE worker with the original interfaces."""
import argparse
import csv
import ctypes
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import tomllib


def run_process(command, timeout, logfile, environment=None):
    start = time.monotonic()
    limit = ""
    resident = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo if sys.platform == "darwin" else None
    if resident:
        resident.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
    with logfile.open("w") as log:
        child = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                                 env=environment)
        while True:
            finished, status, usage = os.wait4(child.pid, os.WNOHANG)
            if finished:
                break
            if resident:
                task = (ctypes.c_uint64 * 12)()
                if resident(child.pid, 4, 0, ctypes.byref(task), ctypes.sizeof(task)) == ctypes.sizeof(task):
                    if task[1] >= 6 * 1024**3:
                        limit = "memory_limit"
            elif sys.platform == "linux":
                try:
                    with open(f"/proc/{child.pid}/status") as info:
                        for line in info:
                            if line.startswith("VmRSS:") and int(line.split()[1]) >= 6 * 1024**2:
                                limit = "memory_limit"
                                break
                except FileNotFoundError:
                    pass
            if not limit and time.monotonic() - start >= timeout:
                limit = "timeout"
            if limit:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                _, status, usage = os.wait4(child.pid, 0)
                break
            time.sleep(0.005)
        child.returncode = os.waitstatus_to_exitcode(status)
    return limit, child.returncode, time.monotonic() - start, usage.ru_maxrss / (1024**2 if resident else 1024)


def run_irene(worker, manifest, output, timeout, patterns=()):
    cases = tomllib.loads(manifest.read_text())["case"]
    output.mkdir(parents=True, exist_ok=True)
    with (output / "irene.csv").open("w", newline="") as csvfile:
        columns = ("case", "expected", "verdict", "status", "seconds", "peak_mib", "detail")
        writer = csv.DictWriter(csvfile, fieldnames=columns)
        writer.writeheader()
        for case in cases:
            if patterns and not any(pattern in case["id"] for pattern in patterns):
                continue
            if "rus-" in case["id"]:
                writer.writerow(dict(case=case["id"], expected=case["truth"], status="out_of_scope",
                                     detail="Uses an unbounded while loop."))
                continue
            job = {**case, **{side + "_abs": str((manifest.parent / case[side]).resolve())
                             for side in ("left", "right")}}
            with tempfile.NamedTemporaryFile("w", suffix=".json") as request:
                json.dump(job, request)
                request.flush()
                path = output / (case["id"] + ".log")
                limit, code, elapsed, memory = run_process([worker, request.name], timeout, path)
            raw = path.read_text()
            payload = next((json.loads(line.split("=", 1)[1])["results"][0]
                            for line in raw.splitlines() if line.startswith("RESULT_JSON=")), {})
            row = dict(case=case["id"], expected=case["truth"], verdict=payload.get("verdict") or "",
                       status=limit or ("error" if code else payload.get("status", "error")),
                       seconds=f"{elapsed:.5f}", peak_mib=f"{memory:.2f}",
                       detail=payload.get("message") or payload.get("evidence") or payload.get("native_result") or "")
            writer.writerow(row)
            csvfile.flush()
            print(f'{row["case"]}: {row["verdict"] or row["status"]} {elapsed:.3f}s', flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worker", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--case", action="append")
    args = parser.parse_args()
    run_irene(args.worker, args.manifest, args.output, args.timeout, args.case)
