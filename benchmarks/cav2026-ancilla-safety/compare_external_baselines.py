"""Measure QCEC and Quokka# on the multi-target dirty-ancilla suite."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

from benchmark_runner import REPOSITORY, load_cases, measure, metadata, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--quokka", required=True, type=Path)
    parser.add_argument("--gpmc", required=True, type=Path)
    parser.add_argument("--suite", choices=("multi", "grover"), default="multi")
    parser.add_argument("--method", choices=("qcec", "quokka", "both"), default="both")
    parser.add_argument("--grover-range", nargs=2, type=int, default=(4, 17))
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--memory-gib", type=float, default=12)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--keep-going", action="store_true",
                        help="continue the Grover scaling sweep after a method reaches a resource limit")
    parser.add_argument("--reuse", type=Path, nargs="*", default=[],
                        help="optional prior baseline attempts with identical inputs and resource limits")
    args = parser.parse_args()
    args.autoq = REPOSITORY / "build/cli/autoq"
    args.autoq_grover = tuple(args.grover_range) if args.suite == "grover" else None
    args.multi_target_only = True
    args.memory_kib = int(args.memory_gib * 1024**2)
    args.quokka = args.quokka.resolve()
    args.gpmc = args.gpmc.resolve()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    logs = output / "logs"
    logs.mkdir(exist_ok=True)
    methods = ("qcec", "quokka") if args.method == "both" else (args.method,)
    cases = [case for case in load_cases(args.smoke, True, args.autoq_grover)
             if len(case["targets"]) > 1]
    if args.suite == "multi":
        # Finish the small mixed and identity cases before potentially hard Grover instances.
        cases.sort(key=lambda case: (case["suite"] != "large_dirty", case["total_qubits"]))
    else:
        cases = [{**case, "suite": "autoq_grover"} for case in cases]
    config = metadata(args)
    config.update(methods=list(methods), suite=args.suite, keep_going=args.keep_going,
                  reuse=[str(p.resolve()) for p in args.reuse])
    missing = {method: config["skipped_methods"][method] for method in methods
               if method in config["skipped_methods"]}
    if missing:
        parser.error(str(missing))
    meta_path = output / "metadata.json"
    history = output / "attempts.jsonl"
    if meta_path.exists() and (not args.resume or json.loads(meta_path.read_text()) != config):
        parser.error("select a fresh directory or resume with identical options")
    write_json(meta_path, config)
    records = defaultdict(list)
    indexed = {case["id"]: case for case in cases}
    if history.exists():
        for line in history.read_text().splitlines():
            record = json.loads(line)
            records[record["case"], record["method"]].append(record)
    with history.open("a", buffering=1) as stream:
        for prior in args.reuse:
            prior_config = json.loads(prior.with_name("metadata.json").read_text())
            if (prior_config["timeout_s"] != args.timeout or prior_config["rss_kib"] != args.memory_kib
                    or prior_config.get("qcec_version") != config.get("qcec_version")
                    or prior_config.get("qiskit_version") != config.get("qiskit_version")):
                parser.error(f"incompatible benchmark resource limits or tool versions in {prior}")
            for line in prior.read_text().splitlines():
                row = json.loads(line)
                case = indexed.get(row["case"])
                if (not case or row["method"] not in methods or case.get("clean")
                        or row["property"] != "dirty" or row["qasm_sha256"] != case["sha256"]
                        or row["targets"] != case["targets"]
                        or row["expected"] not in ("unknown", case["expected_dirty"])):
                    continue
                series = records[row["case"], row["method"]]
                if any(r["repetition"] == row["repetition"] for r in series):
                    continue
                expected = case["expected_dirty"]
                correct = None
                if row["status"] == "completed" and expected != "unknown":
                    correct = row["binary"] == ("safe" if expected == "SAFE" else "unsafe")
                row = {**row, "expected": expected, "matches_expected": correct,
                       "reused_from": str(prior.resolve())}
                series.append(row)
                stream.write(json.dumps(row) + "\n")
        stopped = set()
        for case in cases:
            for method in methods:
                if method in stopped:
                    continue
                series = records[case["id"], method]
                for repetition in range(1, args.repetitions + 1):
                    if any(r["repetition"] == repetition for r in series):
                        continue
                    if repetition > 1 and (not series or series[0]["status"] != "completed"
                                           or series[0]["wall_s"] >= 30):
                        break
                    print(case["id"], method, repetition, end=" ", flush=True)
                    record = measure(args, case, "dirty", method, repetition, logs)
                    series.append(record)
                    stream.write(json.dumps(record) + "\n")
                    print(f"{record['status']} {record['wall_s']:.6f}s ({record['binary']})", flush=True)
                if (args.suite == "grover" and not args.keep_going
                        and any(r["status"] in ("timeout", "memory_limit") for r in series)):
                    stopped.add(method)


if __name__ == "__main__":
    main()
