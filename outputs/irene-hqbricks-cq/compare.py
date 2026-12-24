"""Compare the original observable channels using AutoQ or HQbricks execution."""
import argparse
import csv
import functools
import json
import math
from pathlib import Path
import signal
import subprocess
import time
import tomllib

from channel import (Circuit, DEGREE, F, ONE, ORDER, Unsupported, add, multiply,
                     observable, phase, sqrt2_power, times)
from irene_run import run_process


def bool_value(expr, assignment):
    op, *args = expr
    if op == "bit":
        return assignment[args[0]]
    if op == "literal":
        return args[0]
    values = [bool_value(a, assignment) for a in args]
    if op == "not":
        return not values[0]
    operations = {"and": all, "or": any, "xor": lambda x: sum(x) % 2 != 0,
                  "eq": lambda x: x[0] == x[1], "ne": lambda x: x[0] != x[1]}
    if op not in operations:
        raise Unsupported(f"Classical expression: {op}")
    return operations[op](values)


def reads(expr):
    op, *args = expr
    if op == "bit":
        return {args[0]}
    if op == "literal":
        return set()
    return set().union(*(reads(a) for a in args))


def autoq_program(circuit):
    def emit(commands):
        out = []
        for op, *args in commands:
            if op == "if":
                expr, yes, no = args

                def tests(remaining, assignment):
                    if not remaining:
                        return emit(yes if bool_value(expr, assignment) else no)
                    bit, *rest = remaining
                    a = tests(rest, {**assignment, bit: True})
                    b = tests(rest, {**assignment, bit: False})
                    if a == b:
                        return a
                    if not a:
                        return [f"if (!c[{bit}]) {{", *b, "}"]
                    return [f"if (c[{bit}]) {{", *a, "}"] + (["else {", *b, "}"] if b else [])

                out += tests(sorted(reads(expr)), {})
            elif op == "set":
                out.append(f"SET c[{args[0]}], {int(args[1])};")
            elif op == "measure":
                out.append(f"c[{args[1]}] = measure q[{args[0]}];")
            elif op == "p":
                index, turn = args
                eighths = turn * 8
                if eighths.denominator != 1:
                    raise Unsupported(f"AutoQ FiveTuple phase {turn} turns requires a finer exact angle.")
                gates = {0: (), 1: ("t",), 2: ("s",), 3: ("s", "t"),
                         4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}
                out += [f"{gate} q[{index}];" for gate in gates[int(eighths) % 8]]
            else:
                out.append(op + " " + ", ".join(f"q[{i}]" for i in args) + ";")
        return out

    header = ["OPENQASM 3;", 'include "stdgates.inc";', f"qubit[{circuit.qubit_count}] q;"]
    if circuit.bit_count:
        header.append(f"bit[{circuit.bit_count}] c;")
    return "\n".join(header + emit(circuit.operations)) + "\n"


def autoq_pre(circuit):
    rules = ["[0,1] -> z0", "[1,1] -> v0"]
    for depth in range(1, circuit.qubit_count + 1):
        layer = circuit.qubit_count - depth + 1
        rules += [f"[{layer},1](z{depth - 1},z{depth - 1}) -> z{depth}",
                  f"[{layer},1](v{depth - 1},z{depth - 1}) -> v{depth}"]
    root = f"v{circuit.qubit_count}"
    for bit in range(circuit.bit_count):
        rules.append(f"[0,1]({root}) -> r{bit}")
        root = f"r{bit}"
    return "\n".join([f"Root States {root}", "Transitions", *rules]) + "\n"


def autoq_worlds(path):
    worlds = {}
    vector = None
    with path.open() as lines:
        for line in lines:
            parts = line.split()
            if parts and parts[0] == "W":
                bits = "" if parts[1] == "-" else parts[1]
                vector = {}
                if worlds.get(bits):
                    raise ValueError(f"Nonunique AutoQ execution history: {bits}")
                worlds[bits] = vector
            elif parts and parts[0] == "A":
                basis, *args = map(int, parts[1:])
                value = ()
                for i, coefficient in enumerate(args[:4]):
                    value = add(value, phase(i * (ORDER // 8), F(coefficient)))
                vector[basis] = multiply(value, sqrt2_power(-args[4]))
    return worlds


def hqbricks_input(circuit):
    def validate(operations):
        for op, *args in operations:
            if op == "if":
                validate(args[1])
                validate(args[2])
            if op == "p" and ORDER % args[1].denominator:
                raise Unsupported(f"HQbricks adapter requires a phase in Q(zeta_{ORDER}), got {args[1]} turns.")
    validate(circuit.operations)
    return json.dumps(dict(qubits=circuit.qubit_count, bits=circuit.bit_count, operations=circuit.operations),
                      default=str)


def root_exact(value):
    if not value:
        return ()
    if len(value) != 1 or value[0][0] or value[0][1] < 0:
        raise Unsupported(f"Unsupported exact scalar square root: {value}")
    rational = value[0][1]
    for factor in (1, 2):
        v = rational / factor
        a, b = math.isqrt(v.numerator), math.isqrt(v.denominator)
        if F(a, b)**2 == v:
            return times(sqrt2_power(factor - 1), F(a, b))
    raise Unsupported(f"Unsupported exact scalar square root: {rational}")


def inverse(value):
    coefficients = dict(value)
    a = coefficients.get(0, F(0))
    b = coefficients.get(ORDER // 8, F(0))
    if set(coefficients) - {0, ORDER // 8, DEGREE - ORDER // 8} or coefficients.get(DEGREE - ORDER // 8, 0) != -b:
        raise Unsupported(f"Unsupported exact scalar inverse: {value}")
    return times(add(times(ONE, a), times(sqrt2_power(1), -b)), 1 / (a*a - 2*b*b))


@functools.lru_cache(maxsize=1024)
def phase_turns(turns):
    exponent = F(turns) * ORDER
    if exponent.denominator != 1:
        raise Unsupported(f"Phase outside exact field: {turns} turns")
    return phase(int(exponent))


def hqbricks_scalar(expr):
    op, *args = expr
    if op == "r":
        return times(ONE, F(args[0]))
    if op in ("sin", "cos"):
        a, b = phase_turns(args[0]), phase_turns(-F(args[0]))
        return times(add(a, b), F(1, 2)) if op == "cos" else multiply(add(a, times(b, -1)), phase(-ORDER//4, F(1,2)))
    a = hqbricks_scalar(args[0])
    if op == "sqrt":
        return root_exact(a)
    if op == "inv":
        return inverse(a)
    if op == "neg":
        return times(a, -1)
    b = hqbricks_scalar(args[1])
    return add(a, b) if op == "+" else multiply(a, b)


def hqbricks_worlds(path):
    worlds = {}
    with path.open() as lines:
        for line in lines:
            if line.startswith("H "):
                entry = json.loads(line[2:])
                vector = worlds.setdefault(entry["bits"], {})
                basis = int(entry["basis"])
                term = multiply(phase_turns(entry["phase"]), hqbricks_scalar(entry["scalar"]))
                vector[basis] = add(vector.get(basis, ()), term)
    return worlds


class EngineError(ValueError):
    def __init__(self, status, detail):
        self.status = status
        super().__init__(detail)


def check(circuits, engine, binary, output, timeout, metrics):
    channels = []
    job_files = []
    for idx, circuit in enumerate(circuits):
        if engine == "autoq":
            pre = output / f"{idx}.slsta"
            program = output / f"{idx}.qasm"
            program.write_text(autoq_program(circuit))
            pre.write_text(autoq_pre(circuit))
            job_files.append([pre, program])
        else:
            request = output / f"{idx}.json"
            request.write_text(hqbricks_input(circuit))
            job_files.append([request])
    start = time.monotonic()
    metrics["start"] = start

    def expire(_signal, _frame):
        raise EngineError("timeout", "Exact Choi comparison exceeded the pair timeout.")

    for idx, (circuit, files) in enumerate(zip(circuits, job_files)):
        log = output / f"{idx}.log"
        limit, code, _, rss = run_process([binary, *files], max(0, timeout - (time.monotonic()-start)), log)
        metrics["memory"] = max(rss, metrics.get("memory", 0))
        if limit:
            raise EngineError(limit, f"Pair execution stopped on side {idx + 1}.")
        if code:
            raise EngineError("error", log.read_text()[-2000:].strip())
        remaining = timeout - (time.monotonic() - start)
        if remaining <= 0:
            raise EngineError("timeout", "Execution exhausted the pair timeout.")
        signal.signal(signal.SIGALRM, expire)
        signal.setitimer(signal.ITIMER_REAL, remaining)
        try:
            worlds = (autoq_worlds if engine == "autoq" else hqbricks_worlds)(log)
            if any(len(bits) != circuit.bit_count for bits in worlds):
                raise ValueError("Execution returned an invalid width for the classical store.")
            channels.append(observable(circuit, worlds))
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    if channels[0] == channels[1]:
        return "eq", f"Exact Choi equality ({len(channels[0])} nonzero entries)."
    key = min(key for key in channels[0].keys() | channels[1].keys()
              if channels[0].get(key) != channels[1].get(key))
    return "neq", f"Exact Choi difference at {key}: {channels[0].get(key, ())} versus {channels[1].get(key, ())}."


def run(args):
    manifest = args.manifest.resolve()
    args.output.mkdir(parents=True, exist_ok=True)

    @functools.lru_cache(maxsize=None)
    def lower(source):
        result = subprocess.run([args.lower, manifest.parent / source], capture_output=True, text=True, check=False)
        if result.returncode:
            raise Unsupported(result.stderr.strip())
        return json.loads(result.stdout)

    cases = tomllib.loads(manifest.read_text())["case"]
    with (args.output / f"{args.engine}.csv").open("w", newline="") as stream:
        columns = ("case", "expected", "verdict", "status", "seconds", "peak_mib", "detail")
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for case in cases:
            if args.case and not any(pattern in case["id"] for pattern in args.case):
                continue
            output = args.output / case["id"]
            output.mkdir(exist_ok=True)
            row = dict(case=case["id"], expected=case["truth"], status="completed", verdict="")
            metrics = {}
            try:
                if "rus-" in case["id"]:
                    raise EngineError("out_of_scope", "Uses an unbounded while loop.")
                circuits = [Circuit(lower(case[side]), case, idx) for idx, side in enumerate(("left", "right"))]
                row["verdict"], row["detail"] = check(circuits, args.engine, args.binary, output, args.timeout, metrics)
            except EngineError as error:
                row.update(status=error.status, detail=str(error))
            except Unsupported as error:
                row.update(status="unsupported", detail=str(error))
            except (ValueError, KeyError, IndexError, StopIteration) as error:
                row.update(status="error", detail=f"{type(error).__name__}: {error}")
            elapsed = time.monotonic() - metrics["start"] if "start" in metrics else None
            row["seconds"] = f"{elapsed:.5f}" if elapsed is not None else ""
            row["peak_mib"] = f'{metrics["memory"]:.2f}' if "memory" in metrics else ""
            writer.writerow(row)
            stream.flush()
            print(row, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=("autoq", "hqbricks"))
    parser.add_argument("binary", type=Path)
    parser.add_argument("lower", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--case", action="append")
    run(parser.parse_args())
