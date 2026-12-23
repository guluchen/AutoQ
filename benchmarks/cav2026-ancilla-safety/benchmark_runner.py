"""Run the checked-in CAV 2026 suite and record fresh, resumable measurements."""

from collections import defaultdict
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import platform
import random
import resource
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic


SUITE = Path(__file__).resolve().parent
REPOSITORY = SUITE.parent.parent
MANIFEST = SUITE / "manifest.json"
LARGE_DIRTY_MANIFEST = SUITE / "large-dirty" / "manifest.json"
AUTOQ_GROVER_MANIFEST = REPOSITORY / "benchmarks" / "autoq-grover-dirty" / "manifest.json"
SINGLE_DIRTY = ("autoq-single", "autoq-single-p")
AUTOQ_OPTIONS = {
    "autoq-clean": (),
    "autoq-single": ("--dirty-method", "single", "--decompose-dirty-shift"),
    "autoq-single-p": ("--dirty-method", "single"),
    "autoq-two": ("--dirty-method", "two"),
    "autoq-two-selector": ("--dirty-method", "two-selector"),
    "autoq-2m": ("--dirty-method", "2m"),
}
MODES = {"dirty": (*SINGLE_DIRTY, "autoq-2m", "qcec", "quokka"),
         "clean": ("autoq-clean", "qcec", "quokka")}
DIAGNOSIS = {(True, True): "SAFE", (True, False): "PhaseError",
             (False, True): "LogicError", (False, False): "BothError"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def load_autoq_grover(smoke, size_range):
    first, last = size_range
    manifest = json.loads(AUTOQ_GROVER_MANIFEST.read_text())
    entries = [entry for entry in manifest["cases"] if entry["id"].isdigit() and entry["dirty_qasm"]
               and first <= entry["search_qubits"] <= last]
    entries.sort(key=lambda entry: entry["search_qubits"])
    if [entry["search_qubits"] for entry in entries] != list(range(first, last + 1)):
        raise ValueError("The requested range must contain only available dirty Grover sizes (03–21).")
    cases = []
    for entry in entries[:1] if smoke else entries:
        qasm = AUTOQ_GROVER_MANIFEST.parent / entry["dirty_qasm"]
        if digest(qasm) != entry["dirty_sha256"]:
            raise ValueError(f"Manifest hash does not match {qasm}")
        targets = [[wire, int(wire.split("[")[1][:-1])] for wire in entry["dirty_targets"]]
        case_id = "autoq_grover_" + entry["id"]
        cases.append({**entry, "id": case_id, "original_id": case_id, "label": "Grover/" + entry["id"],
                      "family": "AutoQ Grover", "suite": "multi_target", "path": str(qasm), "targets": targets,
                      "register_size": len(targets), "sha256": entry["dirty_sha256"]})
    return cases


def load_cases(smoke, multi_target_only=False, autoq_grover=None):
    if autoq_grover is not None:
        return load_autoq_grover(smoke, autoq_grover)
    manifest = json.loads(MANIFEST.read_text())
    originals = sorted(manifest["cases"], key=lambda c: (c["total_qubits"], c["gate_count"]))
    groups = (("variant", manifest["rotation_variants"]), ("original", originals),
              ("multi_target", manifest["multi_target_cases"]))
    smoke_cases = {"appendix_grover_11", "appendix_grover_19", "appendix_mcx_199",
                   "bridge_phase_11", "bridge_phase_11_supported", "appendix_mcx_199_m2", "appendix_grover_7_m2"}
    cases = []
    for suite, entries in groups:
        if multi_target_only and suite != "multi_target":
            continue
        for entry in entries:
            if smoke and entry["id"] not in smoke_cases:
                continue
            qasm = SUITE / entry["qasm_path"]
            expected_hash = entry["source"]["sha256"] if suite == "original" else entry["sha256"]
            if digest(qasm) != expected_hash:
                raise ValueError(f"Manifest hash does not match {qasm}")
            targets = ([[target["qubit"], target["flat_index"]] for target in entry["targets"]]
                       if suite == "multi_target" else [[entry["target"], entry["target_flat_index"]]])
            cases.append({**entry, "suite": suite, "path": str(qasm), "targets": targets, "sha256": expected_hash})
    large_smoke = {"large_dirty_identity_8", "large_dirty_borrowed_mcx_4", "large_dirty_phase_leak_4"}
    for entry in json.loads(LARGE_DIRTY_MANIFEST.read_text()):
        if smoke and entry["id"] not in large_smoke:
            continue
        qasm = SUITE / entry["qasm_path"]
        if digest(qasm) != entry["sha256"]:
            raise ValueError(f"Manifest hash does not match {qasm}")
        targets = [[f"q[{wire}]", wire] for wire in entry["dirty"]]
        cases.append({**entry, "suite": "large_dirty", "path": str(qasm), "targets": targets})
    return cases


def environment(quokka, scratch=None):
    result = {**os.environ, "PYTHONUNBUFFERED": "1",
              "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
              "VECLIB_MAXIMUM_THREADS": "1"}
    if quokka is not None:
        result["PYTHONPATH"] = str(quokka)
    if scratch:
        result["TMPDIR"] = str(scratch)
    return result


def metadata(args):
    if not (args.autoq.is_file() and os.access(args.autoq, os.X_OK)):
        raise ValueError(f"AutoQ is not executable at {args.autoq}")
    help_text = subprocess.run([str(args.autoq), "ancilla", "--help"],
                               capture_output=True, text=True, check=True).stdout
    if "--decompose-dirty-shift" not in help_text:
        raise ValueError(f"Rebuild AutoQ at {args.autoq}: the single-check comparison requires --decompose-dirty-shift.")
    env = environment(args.quokka)
    skipped = {}
    qcec = subprocess.run([sys.executable, "-c", "from mqt import qcec; from qiskit import QuantumCircuit, qasm2"],
                          env=env, capture_output=True, text=True)
    if qcec.returncode:
        detail = qcec.stderr.strip().splitlines()
        skipped["qcec"] = "MQT QCEC or Qiskit could not be imported"
        if detail:
            skipped["qcec"] += ": " + detail[-1]
    gpmc_available = args.gpmc is not None and args.gpmc.is_file() and os.access(args.gpmc, os.X_OK)
    if args.quokka is None:
        probe = subprocess.run(
            [sys.executable, "-c", "from importlib.util import find_spec; "
             "spec = find_spec('quokka_sharp'); print(spec.origin if spec else '')"],
            env=env, capture_output=True, text=True, check=True)
        quokka_init = Path(probe.stdout.strip())
    else:
        quokka_init = args.quokka / "quokka_sharp" / "__init__.py"
    missing = []
    if not quokka_init.is_file():
        missing.append("Quokka# source or Python package (use --quokka)")
    if not gpmc_available:
        missing.append("executable GPMC solver (use --gpmc or put gpmc on PATH)")
    if missing:
        skipped["quokka"] = "Missing " + " and ".join(missing)
    for method, reason in skipped.items():
        print(f"Warning: skipping {method}: {reason}", file=sys.stderr)
    try:
        numpy_version = version("numpy")
    except PackageNotFoundError:
        numpy_version = None
    quokka = quokka_init.parent
    stack, maximum = resource.getrlimit(resource.RLIMIT_STACK)
    desired = 65520 * 1024
    if maximum != resource.RLIM_INFINITY:
        desired = min(desired, maximum)
    if stack != resource.RLIM_INFINITY and stack < desired:
        try:
            resource.setrlimit(resource.RLIMIT_STACK, (desired, maximum))
        except (OSError, ValueError):
            pass
    grover_range = getattr(args, "autoq_grover", None)
    return {"autoq_binary_sha256": digest(args.autoq), "dataset_sha256": digest(MANIFEST),
            "large_dirty_dataset_sha256": digest(LARGE_DIRTY_MANIFEST),
            "autoq_grover_range": list(grover_range) if grover_range is not None else None,
            "autoq_grover_manifest_sha256": digest(AUTOQ_GROVER_MANIFEST) if grover_range is not None else None,
            "qcec_version": None if "qcec" in skipped else version("mqt.qcec"),
            "qiskit_version": None if "qcec" in skipped else version("qiskit"),
            "numpy_version": numpy_version, "python_version": platform.python_version(),
            "gpmc_sha256": digest(args.gpmc) if gpmc_available else None,
            "quokka_modules": {str(p.relative_to(quokka)): digest(p) for p in sorted(quokka.rglob("*.py"))}
            if quokka_init.is_file() else {},
            "skipped_methods": skipped,
            "reproduction_scripts": {p.name: digest(p) for p in sorted(SUITE.glob("*.py"))},
            "timeout_s": args.timeout, "rss_kib": args.memory_kib,
            "stack_bytes": resource.getrlimit(resource.RLIMIT_STACK)[0],
            "platform": platform.platform(), "processor": platform.processor(),
            "smoke": args.smoke, "repetitions": args.repetitions, "multi_target_only": args.multi_target_only}


def parse_events(path):
    phase, legs = {}, []
    for line in path.read_text(errors="replace").splitlines():
        name, _, payload = line.partition(" ")
        if name == "BENCH_PHASE":
            phase = json.loads(payload)
        elif name == "BENCH_LEG":
            legs.append(json.loads(payload))
    return phase, legs


def group_rss(pgid):
    lines = subprocess.check_output(["ps", "-axo", "pgid=,rss="], text=True).splitlines()
    return sum(int(rss) for group, rss in map(str.split, lines) if group == str(pgid))


def kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def timed_process(command, args, stdout_path, stderr_path):
    """Return wall time, exit code, and sampled process-group resource data."""
    state = {"peak": 0, "cap": None}
    done = Event()
    with TemporaryDirectory(prefix="ancilla-case-") as scratch, \
            stdout_path.open("w") as stdout, stderr_path.open("w") as stderr:
        started = monotonic()
        with subprocess.Popen(command, cwd=scratch, env=environment(args.quokka, scratch),
                              stdout=stdout, stderr=stderr, start_new_session=True) as process:
            def monitor():
                while not done.is_set():
                    try:
                        state["peak"] = max(state["peak"], group_rss(process.pid))
                    except (OSError, subprocess.CalledProcessError, ValueError) as error:
                        state["monitor_error"] = str(error)
                        kill_group(process)
                        return
                    remaining = args.timeout - (monotonic() - started)
                    if remaining <= 0:
                        state["cap"] = "timeout"
                    elif state["peak"] >= args.memory_kib:
                        state["cap"] = "memory_limit"
                    if state["cap"]:
                        if process.poll() is not None:
                            state["cap"] = None
                            return
                        kill_group(process)
                        return
                    done.wait(min(0.1, remaining))

            observer = Thread(target=monitor, daemon=True)
            observer.start()
            try:
                process.wait()
            except BaseException:
                kill_group(process)
                raise
            finally:
                wall = monotonic() - started
                done.set()
                observer.join()
    if "monitor_error" in state:
        raise ValueError(f"Process resource monitoring failed: {state['monitor_error']}")
    return wall, process.returncode, state


def command_for(args, case, property_name, method):
    if method in AUTOQ_OPTIONS:
        targets = ",".join(name for name, _ in case["targets"])
        command = [str(args.autoq), "ancilla", case["path"], "--" + property_name, targets,
                   "--stats-json", *AUTOQ_OPTIONS[method]]
        if case.get("clean"):
            command.extend(("--clean", ",".join(f"q[{wire}]" for wire in case["clean"])))
        return command
    return [sys.executable, str(SUITE / "baseline.py"), method, case["path"],
            json.dumps(case["targets"]), property_name, str(args.gpmc), str(args.timeout),
            json.dumps(case.get("clean", []))]


def measure(args, case, property_name, method, repetition, logs, *, timing=None):
    command = command_for(args, case, property_name, method)
    label = f"{case['id']}__{property_name}__{method}__{repetition}"
    stdout, stderr = logs / (label + ".out"), logs / (label + ".err")
    wall, code, state = (timing or timed_process)(command, args, stdout, stderr)
    phase, legs = parse_events(stdout)
    error = stderr.read_text(errors="replace")[-2200:]
    if method in (*SINGLE_DIRTY, "autoq-two-selector") or property_name == "clean":
        expected_legs = 1
    elif method == "autoq-two":
        expected_legs = 2
    else:
        expected_legs = 2 * len(case["targets"])
    if method == "qcec" and case.get("clean"):
        expected_legs += 1
    checks = [leg["pass"] for leg in legs]
    complete = len(checks) == expected_legs and None not in checks
    binary = "unsafe" if False in checks else "safe" if complete else None
    diagnosis = (DIAGNOSIS[tuple(checks)] if complete and len(checks) == 2
                 and property_name == "dirty" and method != "autoq-two" else None)
    status = state["cap"]
    if status is None:
        if code:
            status = "unsupported" if "angle" in error and "is not a multiple of pi!" in error else "error"
            binary = None
        elif any(leg.get("probability") == "TIMEOUT" for leg in legs):
            status = "timeout"
        else:
            status = "completed" if complete else "inconclusive"
    expected = case["expected_" + property_name]
    correct = None
    if status == "completed" and expected != "unknown":
        correct = binary == ("safe" if expected == "SAFE" else "unsafe") and (diagnosis is None or diagnosis == expected)

    def duration(key):
        values = [leg[key] for leg in legs if key in leg]
        return sum(values) if values else None

    return {"suite": case["suite"], "case": case["id"], "property": property_name, "method": method,
            "repetition": repetition, "status": status, "binary": binary, "diagnosis": diagnosis,
            "expected": expected, "matches_expected": correct, "wall_s": wall,
            "sampled_peak_rss_kib": state["peak"], "completed_legs": len(legs), "expected_legs": expected_legs,
            "gate_execution_s": duration("gate_execution_s"), "inclusion_s": duration("inclusion_s"),
            "last_phase": phase, "legs": legs, "exit_code": code, "stderr_tail": error,
            "qasm_sha256": case["sha256"], "targets": case["targets"], "command": command}


def run_campaign(args, cases):
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    logs = output / "logs"
    logs.mkdir(exist_ok=True)
    history = output / "attempts.jsonl"
    metadata_path = output / "metadata.json"
    if (history.exists() or metadata_path.exists()) and not args.resume:
        raise ValueError(f"{output} already contains a campaign. Choose a new directory or pass --resume.")
    current = metadata(args)
    if metadata_path.exists() and json.loads(metadata_path.read_text()) != current:
        raise ValueError("Resume requires the same cases, tools, and resource limits.")
    write_json(metadata_path, current)
    records = defaultdict(list)
    if history.exists():
        for line in history.read_text().splitlines():
            record = json.loads(line)
            records[record["case"], record["property"], record["method"]].append(record)
    available = {prop: tuple(method for method in methods if method not in current["skipped_methods"])
                 for prop, methods in MODES.items()}
    schedule = [(case, prop, methods) for case in cases for prop, methods in available.items()
                if case["suite"] != "large_dirty" and (case["suite"] != "multi_target" or prop == "dirty")]
    schedule.extend((case, "dirty", SINGLE_DIRTY) for case in cases if case["suite"] == "large_dirty")
    with history.open("a", buffering=1) as stream:
        pending = schedule
        for repetition in range(1, args.repetitions + 1):
            for case, prop, methods in pending:
                ordering = list(methods)
                random.Random(f"cav26:{case['id']}:{prop}:{repetition}").shuffle(ordering)
                for method in ordering:
                    series = records[case["id"], prop, method]
                    if any(record["repetition"] == repetition for record in series):
                        continue
                    print(f"{case['id']} {prop} {method} #{repetition}", end=" ", flush=True)
                    result = measure(args, case, prop, method, repetition, logs)
                    series.append(result)
                    stream.write(json.dumps(result) + "\n")
                    print(f"{result['status']} {result['wall_s']:.3f}s", flush=True)
            if repetition == 1:
                pending = [(case, prop, methods) for case, prop, methods in schedule
                           if all(series[0]["status"] == "completed" and series[0]["matches_expected"] is True
                                  and series[0]["wall_s"] < 30
                                  for series in (records[case["id"], prop, method] for method in methods))]
    return records, current
