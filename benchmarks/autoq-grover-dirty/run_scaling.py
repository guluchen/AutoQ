"""Run the pinned Grover sizes in order through the first resource limit."""

import argparse
import json
from math import isfinite
from pathlib import Path
from resource import RLIMIT_STACK, RLIM_INFINITY, getrlimit, setrlimit
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE.parent / "cav2026-ancilla-safety"))
from benchmark_runner import digest, measure, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--autoq", type=Path, default=REPO / "build/cli/autoq")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--start", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--memory-gib", type=float, default=12)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not (isfinite(args.timeout) and args.timeout > 0 and isfinite(args.memory_gib) and args.memory_gib > 0):
        parser.error("timeout and memory limits must be positive")
    args.autoq = args.autoq.resolve()
    args.output_dir = args.output_dir.resolve()
    args.memory_kib = max(1, int(args.memory_gib * 1024**2))
    args.quokka = None
    out = args.output_dir
    logs = out / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    manifest = HERE / "manifest.json"
    cases = [case for case in json.loads(manifest.read_text())["cases"]
             if case["id"].isdigit() and case["search_qubits"] >= args.start and case["dirty_qasm"]]
    if not cases:
        parser.error("no dirty-safe Grover variants at the requested start size")
    # Raise the stack limit and record the same SWTA build provenance as the
    # cross-tool runner. The large sweep itself only invokes AutoQ.
    soft, hard = getrlimit(RLIMIT_STACK)
    desired = 65520 * 1024 if hard == RLIM_INFINITY else min(hard, 65520 * 1024)
    if soft != RLIM_INFINITY and soft < desired:
        try:
            setrlimit(RLIMIT_STACK, (desired, hard))
        except (OSError, ValueError):
            pass
    record = {"binary_sha256": digest(args.autoq), "manifest_sha256": digest(manifest),
              "timeout_s": args.timeout, "sampled_rss_limit_kib": args.memory_kib,
              "start": args.start, "method": "autoq-single-p", "stack_bytes": getrlimit(RLIMIT_STACK)[0]}
    configuration = out / "configuration.json"
    history = out / "attempts.jsonl"
    if configuration.exists() and (not args.resume or json.loads(configuration.read_text()) != record):
        parser.error("use a fresh output directory or --resume with the original options and executable")
    write_json(configuration, record)
    previous = {row["case"]: row for row in map(json.loads, history.read_text().splitlines())} if history.exists() else {}
    with history.open("a", buffering=1) as stream:
        for case in cases:
            qasm = HERE / case["dirty_qasm"]
            if digest(qasm) != case["dirty_sha256"]:
                raise ValueError(f"Unexpected QASM hash at {qasm}")
            selection = [[name, int(name.split("[")[1][:-1])] for name in case["dirty_targets"]]
            result = previous.get(case["id"])
            if result is None:
                print(f"START Grover/{case['id']} {case['total_qubits']} qubits, {len(selection)} dirty targets",
                      flush=True)
                result = measure(args, {**case, "suite": "grover_scaling", "path": str(qasm),
                                       "targets": selection, "sha256": case["dirty_sha256"]},
                                 "dirty", "autoq-single-p", 1, logs)
                stream.write(json.dumps(result) + "\n")
            phase = result["last_phase"].get("phase", "load")
            print(f"RESULT Grover/{case['id']} {result['status']} {result['binary']} "
                  f"{result['wall_s']:.6f}s phase={phase}", flush=True)
            if result["status"] != "completed" or result["matches_expected"] is not True:
                break


if __name__ == "__main__":
    main()
