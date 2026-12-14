#!/usr/bin/env python3
"""Compare the two SWTA shift implementations with a fixed qubit layout."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


def workload(family, count):
    if family == "identity":
        return f"OPENQASM 2.0;\nqreg q[{count}];\n", list(range(count)), []

    # Interleave borrowed wires and controls. The two passes toggle the target
    # only when all controls are set, restoring the borrowed wires exactly.
    controls = list(range(0, 2 * count, 2)) + [2 * count, 2 * count + 1]
    dirty = list(range(1, 2 * count, 2))
    target, clean = 2 * count + 2, 2 * count + 3

    def ccx(a, b, c):
        return f"ccx q[{a}], q[{b}], q[{c}];"

    chain = [ccx(controls[0], controls[1], dirty[0])]
    chain += [ccx(controls[i + 1], dirty[i - 1], dirty[i]) for i in range(1, count)]
    toggle = ccx(controls[-1], dirty[-1], target)
    gates = [f"h q[{target}];", f"t q[{target}];"]
    gates += chain + [toggle] + chain[::-1] + chain[1:] + [toggle] + chain[:0:-1]
    gates += [f"cx q[{target}], q[{clean}];", f"t q[{clean}];", f"cx q[{target}], q[{clean}];"]
    if family == "phase-leak":
        gates.append(f"z q[{dirty[-1]}];")
    return "\n".join(["OPENQASM 2.0;", f"qreg q[{clean + 1}];", *gates, ""]), dirty, [clean]


def measure(command, expected, timeout):
    start = perf_counter()
    process = subprocess.run(command, capture_output=True, text=True, check=False, timeout=timeout)
    wall = perf_counter() - start
    if process.returncode:
        raise RuntimeError(f"{command} exited with {process.returncode}:\n{process.stdout}{process.stderr}")
    records = [json.loads(line.removeprefix("BENCH_LEG ")) for line in process.stdout.splitlines()
               if line.startswith("BENCH_LEG ")]
    if len(records) != 1 or records[0]["pass"] != expected:
        raise RuntimeError(f"Unexpected verdict for {command}:\n{process.stdout}{process.stderr}")
    return records[0] | {"wall_s": wall}


def main():
    widths = {"identity": (1, 8, 16, 32, 48),
              "borrowed-mcx": (1, 4, 8, 12, 16),
              "phase-leak": (1, 4, 8, 12, 16)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--autoq", type=Path, default=Path("build/cli/autoq"))
    parser.add_argument("--original", type=Path, help="Also measure a pre-optimization AutoQ executable.")
    parser.add_argument("--family", choices=widths, nargs="+", default=tuple(widths))
    parser.add_argument("--widths", type=int, nargs="+", help="Override each family's dirty-register sizes.")
    parser.add_argument("--runs", type=int, default=7, help="Timed runs per variant, after one warmup.")
    parser.add_argument("--timeout", type=float, default=30, help="Seconds per process.")
    args = parser.parse_args()
    if args.runs < 1 or (args.widths and min(args.widths) < 1) or args.timeout <= 0:
        parser.error("widths, runs, and timeout must be positive")

    autoq = str(args.autoq.resolve())
    variants = [("direct", [autoq]), ("decomposed", [autoq, "--decompose-dirty-shift"])]
    if args.original:
        variants.append(("original", [str(args.original.resolve())]))

    times = ("setup_s", "gate_execution_s", "inclusion_s", "elapsed_s", "wall_s")
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(["family", "dirty_qubits", "variant", "verdict", "operations", "states", "transitions",
                     *("median_" + name.removesuffix("_s") + "_ms" for name in times)])
    with TemporaryDirectory(prefix="autoq-shift-") as folder:
        for family in args.family:
            for count in args.widths or widths[family]:
                circuit, dirty, clean = workload(family, count)
                path = Path(folder) / "circuit.qasm"
                path.write_text(circuit, encoding="utf-8")
                common = ["ancilla", str(path), "--stats-json", "--dirty", ",".join(map(str, dirty))]
                if clean:
                    common += ["--clean", ",".join(map(str, clean))]
                samples = {name: [] for name, _ in variants}
                timed_out = set()
                layout = None
                for run in range(args.runs + 1):
                    first = run % len(variants)
                    for name, (binary, *flags) in variants[first:] + variants[:first]:
                        if name in timed_out:
                            continue
                        try:
                            stats = measure([binary, *common, *flags], family != "phase-leak", args.timeout)
                        except subprocess.TimeoutExpired:
                            timed_out.add(name)
                            continue
                        if name != "original":
                            if layout is None:
                                layout = stats["wire_to_level"]
                            elif stats["wire_to_level"] != layout:
                                raise RuntimeError(f"Qubit layout differs between matched variants for {family}, {count}")
                        if run:
                            samples[name].append(stats)
                for name, runs in samples.items():
                    if name in timed_out:
                        output.writerow([family, count, name, "timeout", *([""] * (3 + len(times)))])
                        continue
                    stats = runs[0]
                    output.writerow([family, count, name, "pass" if stats["pass"] else "fail",
                                     stats["gates"], stats["states"], stats["transitions"],
                                     *(f"{1000 * median(run[key] for run in runs):.6f}" for key in times)])
                sys.stdout.flush()


if __name__ == "__main__":
    main()
