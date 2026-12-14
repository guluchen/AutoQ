"""Collect fresh SWTA checkpoints for the two Grover examples in the tables."""

import errno
import json
import os
from pathlib import Path
import pty
import re
from select import select
from subprocess import Popen
from tempfile import TemporaryDirectory
from time import monotonic_ns

from benchmark_runner import command_for, digest, environment, kill_group, write_json


EXAMPLES = ("appendix_grover_11", "appendix_grover_19")
METHODS = {"single": ("joint",), "single-p": ("joint",), "2m": ("Z", "X")}
CHECKPOINT = re.compile(rb"SWTA after gate (\d+): (\d+) states, (\d+) transitions\.")


def instrument(case, destination):
    program = Path(case["path"]).read_text().splitlines()
    header, gates = program[:5], program[5:]
    assert len(gates) == case["gate_count"] and all(line.endswith(";") for line in gates)
    oracle_calls = [i for i, gate in enumerate(gates) if gate.startswith("ccx ") and gate.endswith(",ph_ase[0];")]
    assert len(oracle_calls) % 2 == 0
    starts = oracle_calls[::2]
    assert len(starts) >= 2
    first_round = gates[starts[0]:starts[1]]
    assert all(gates[start:end] == first_round for start, end in zip(starts, starts[1:]))
    stops = [*starts, len(gates)]
    lines = header[:]
    for start, end in zip([0, *stops], stops):
        lines.extend(gates[start:end])
        lines.append("PRINT_STATS;")
    destination.write_text("\n".join(lines) + "\n")
    return stops


def measure(args, command, expected_bases, stops):
    master, slave = pty.openpty()
    try:
        process = Popen(command, stdout=slave, stderr=slave, env=environment(args.quokka),
                        start_new_session=True)
    except BaseException:
        os.close(master)
        raise
    finally:
        os.close(slave)

    deadline = monotonic_ns() + int(args.timeout * 1e9)
    samples, checkpoints = [], []
    previous = None
    buffer = b""
    try:
        while True:
            remaining = max(0, (deadline - monotonic_ns()) / 1e9)
            if not remaining or not select([master], [], [], remaining)[0]:
                return {"status": "timeout", "legs": samples}
            try:
                packet = os.read(master, 16384)
            except OSError as exc:
                if exc.errno != errno.EIO:
                    raise
                packet = b""
            if not packet:
                break
            now = monotonic_ns()
            *lines, buffer = (buffer + packet).split(b"\n")
            for line in lines:
                if match := CHECKPOINT.fullmatch(line.strip()):
                    gates, states, transitions = map(int, match.groups())
                    interval = (now - previous) / 1e9 if previous is not None and now > previous else None
                    checkpoints.append({"gates": gates, "states": states, "transitions": transitions,
                                        "interval_s": interval})
                    previous = now
                if line.startswith(b"BENCH_LEG "):
                    leg = json.loads(line.split(b" ", 1)[1])
                    prefix = (leg["gates"] - stops[-1]) // 2
                    assert [point["gates"] for point in checkpoints] == [stop + prefix for stop in stops]
                    samples.append({"leg": leg, "checkpoints": checkpoints})
                    previous, checkpoints = None, []
        correct = process.wait() == 0 and tuple(item["leg"]["basis"] for item in samples) == expected_bases
        return {"status": "completed" if correct else "error", "legs": samples}
    finally:
        os.close(master)
        if process.poll() is None:
            kill_group(process)
        process.wait()


def run_profiles(args, cases, attempts):
    output = args.output_dir / "grover-round-profile.json"
    if args.resume and output.exists():
        return json.loads(output.read_text())
    profiles = {}
    indexed = {case["id"]: case for case in cases}
    trials = 1 if args.smoke else 7
    with TemporaryDirectory(prefix="ancilla-grover-profile-") as scratch:
        for case_id in EXAMPLES:
            case = indexed[case_id]
            qasm = Path(scratch) / (case_id + ".qasm")
            stops = instrument(case, qasm)
            instrumented = {**case, "path": str(qasm)}
            cases_by_method = {method: [] for method in METHODS}
            print(f"{case_id} profiling {len(stops) - 1} rounds", flush=True)
            for trial in range(trials + (0 if args.smoke else 1)):
                for method in METHODS if trial % 2 == 0 else reversed(METHODS):
                    backend = "autoq-" + method
                    command = command_for(args, instrumented, "dirty", backend)
                    sample = measure(args, command, METHODS[method], stops)
                    reference = attempts[case_id, "dirty", backend][0]
                    for entry, original in zip(sample["legs"], reference["legs"]):
                        for field in ("basis", "pass", "gates", "states", "transitions", "wire_to_level"):
                            if entry["leg"].get(field) != original.get(field):
                                raise ValueError(f"{case_id} {method}: checkpoint run changed {field}")
                    if trial or args.smoke:
                        cases_by_method[method].append(sample)
            profiles[case_id] = {"source_sha256": case["sha256"], "instrumented_sha256": digest(qasm),
                                 "source_gates_at_checkpoints": stops, "trials": cases_by_method}
    profile = {"trials_per_method": trials, "cases": profiles}
    write_json(output, profile)
    return profile
