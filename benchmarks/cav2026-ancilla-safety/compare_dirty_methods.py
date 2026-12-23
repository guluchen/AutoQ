"""Compare the three dirty-ancilla strategies using the existing circuits."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from math import isfinite
from pathlib import Path
import platform
import random
import resource
from statistics import median

from benchmark_runner import (AUTOQ_GROVER_MANIFEST, LARGE_DIRTY_MANIFEST, MANIFEST,
                              REPOSITORY, digest, load_cases, measure, write_json)


METHODS = ("autoq-single-p", "autoq-two", "autoq-2m")
LABELS = ("Single", "Two", "2m")


def cell(records):
    if not records:
        return "—"
    first = records[0]
    if first["status"] != "completed":
        phase = first["last_phase"].get("phase", "load")
        basis = first["last_phase"].get("basis", "")
        return f"{first['status']} ({phase} {basis})"
    result = median(r["wall_s"] for r in records if r["status"] == "completed")
    return f"{result:.6f}"


def report(output, cases, records, config):
    lines = ["# Dirty-ancilla comparison", "",
             "End-to-end wall time in seconds. Cells use the median of completed repetitions.",
             f"Limits per attempt: {config['timeout_s']:g} s (CAV), "
             f"{config['grover_timeout_s']:g} s (AutoQ Grover), {config['memory_gib']:g} GiB RSS.", "",
             "| Suite | Method | Completed | Correct | Timeout | Memory | Unsupported | Other | Pending |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    suites = list(dict.fromkeys(case["suite"] for case in cases))
    summary = {}
    for suite in suites:
        subset = [case for case in cases if case["suite"] == suite]
        summary[suite] = {}
        for method, label in zip(METHODS, LABELS):
            attempts = [records[case["id"], method][0] for case in subset if records[case["id"], method]]
            counts = Counter(r["status"] for r in attempts)
            correct = sum(r["matches_expected"] is True for r in attempts)
            pending = len(subset) - len(attempts)
            other = sum(n for status, n in counts.items()
                        if status not in ("completed", "timeout", "memory_limit", "unsupported"))
            lines.append(f"| {suite} | {label} | {counts['completed']} | {correct} | {counts['timeout']} | "
                         f"{counts['memory_limit']} | {counts['unsupported']} | {other} | {pending} |")
            summary[suite][method] = {"cases": len(subset), "status": dict(counts), "correct": correct,
                                      "mismatches": sum(r["matches_expected"] is False for r in attempts),
                                      "pending": pending}
    lines.extend(["", "## Per-case measurements", "",
                  "| Suite | Case | Qubits | Dirty | Expected | Single | Two | 2m |",
                  "| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |"])
    for case in cases:
        values = [cell(records[case["id"], method]) for method in METHODS]
        lines.append(f"| {case['suite']} | {case['id']} | {case['total_qubits']} | {len(case['targets'])} | "
                     f"{case['expected_dirty']} | " + " | ".join(values) + " |")
    (output / "REPORT.md").write_text("\n".join(lines) + "\n")
    write_json(output / "summary.json", summary)
    fields = ("suite", "case", "qubits", "dirty", "method", "repetition", "status", "binary", "expected",
              "matches_expected", "wall_s", "setup_s", "gate_execution_s", "inclusion_s", "sampled_peak_rss_kib",
              "completed_legs", "expected_legs", "last_phase", "last_basis")
    with (output / "measurements.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for case in cases:
            for method in METHODS:
                for record in records[case["id"], method]:
                    writer.writerow({**record, "suite": case["suite"], "qubits": case["total_qubits"],
                                     "dirty": len(case["targets"]),
                                     "setup_s": sum(leg["setup_s"] for leg in record["legs"]) if record["legs"] else None,
                                     "last_phase": record["last_phase"].get("phase"),
                                     "last_basis": record["last_phase"].get("basis")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--autoq", type=Path, default=REPOSITORY / "build/cli/autoq")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--suite", choices=("all", "cav", "multi", "grover"), default="all",
                        help="multi selects the CAV and synthetic cases with at least two dirty targets")
    parser.add_argument("--grover-range", nargs=2, type=int, default=(4, 17), metavar=("FIRST", "LAST"))
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--grover-timeout", type=float, default=600)
    parser.add_argument("--memory-gib", type=float, default=12)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not (all(isfinite(v) and v > 0 for v in (args.timeout, args.grover_timeout, args.memory_gib))
            and args.repetitions > 0 and 3 <= args.grover_range[0] <= args.grover_range[1] <= 21):
        parser.error("invalid resource limits, repetitions or Grover range")
    args.autoq = args.autoq.resolve()
    args.quokka = None
    args.memory_kib = max(1, int(args.memory_gib * 1024**2))
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    logs = output / "logs"
    logs.mkdir(exist_ok=True)
    cases = load_cases(args.smoke, multi_target_only=args.suite == "multi") if args.suite != "grover" else []
    if args.suite == "multi":
        cases = [case for case in cases if len(case["targets"]) > 1]
    if args.suite in ("all", "grover"):
        grover = load_cases(args.smoke, autoq_grover=tuple(args.grover_range))
        cases.extend({**case, "suite": "autoq_grover"} for case in grover)
    soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
    desired = 65520 * 1024 if hard == resource.RLIM_INFINITY else min(hard, 65520 * 1024)
    if soft != resource.RLIM_INFINITY and soft < desired:
        try:
            resource.setrlimit(resource.RLIMIT_STACK, (desired, hard))
        except (OSError, ValueError):
            pass
    config = {"binary_sha256": digest(args.autoq), "suite": args.suite,
              "manifest_hashes": {"cav": digest(MANIFEST), "large_dirty": digest(LARGE_DIRTY_MANIFEST),
                                  "grover": digest(AUTOQ_GROVER_MANIFEST)},
              "runner_sha256": digest(Path(__file__).with_name("benchmark_runner.py")),
              "comparison_sha256": digest(Path(__file__)), "methods": list(METHODS),
              "timeout_s": args.timeout, "grover_timeout_s": args.grover_timeout,
              "memory_gib": args.memory_gib, "repetitions": args.repetitions, "smoke": args.smoke,
              "grover_range": list(args.grover_range), "platform": platform.platform(),
              "stack_bytes": resource.getrlimit(resource.RLIMIT_STACK)[0]}
    metadata = output / "metadata.json"
    history = output / "attempts.jsonl"
    if metadata.exists() and (not args.resume or json.loads(metadata.read_text()) != config):
        parser.error("select a fresh directory or resume with the original options and binary")
    write_json(metadata, config)
    records = defaultdict(list)
    if history.exists():
        for line in history.read_text().splitlines():
            record = json.loads(line)
            records[record["case"], record["method"]].append(record)
    with history.open("a", buffering=1) as stream:
        for repetition in range(1, args.repetitions + 1):
            for case in cases:
                if repetition > 1 and not all(records[case["id"], method]
                        and records[case["id"], method][0]["matches_expected"] is True
                        and records[case["id"], method][0]["wall_s"] < 30 for method in METHODS):
                    continue
                args.timeout = config["grover_timeout_s"] if case["suite"] == "autoq_grover" else config["timeout_s"]
                methods = list(METHODS)
                random.Random(f"dirty-methods:{case['id']}:{repetition}").shuffle(methods)
                for method in methods:
                    series = records[case["id"], method]
                    if any(record["repetition"] == repetition for record in series):
                        continue
                    print(case["id"], method, repetition, end=" ", flush=True)
                    result = measure(args, case, "dirty", method, repetition, logs)
                    series.append(result)
                    stream.write(json.dumps(result) + "\n")
                    print(f"{result['status']} {result['wall_s']:.6f}s ({result['binary']})", flush=True)
                report(output, cases, records, config)
    report(output, cases, records, config)


if __name__ == "__main__":
    main()
