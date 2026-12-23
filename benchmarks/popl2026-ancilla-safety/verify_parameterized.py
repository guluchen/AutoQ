"""All-width ancilla safety on the pinned POPL 2026 WTT benchmark circuits."""

import argparse
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "tools"))
import swta_inclusion as swta

ZERO = Fraction(0)
ONE = Fraction(1)
INV_SQRT2 = swta.coefficient((ZERO, Fraction(1, 2), ZERO, Fraction(-1, 2)))
NATIVE_ZERO = [0, 0, 0, 0, 0]
NATIVE_ONE = [1, 0, 0, 0, 0]
NATIVE_PLUS = [0, 1, 0, -1, 2]


@dataclass(frozen=True)
class Case:
    name: str
    layout: object
    alphabet: tuple
    role_symbols: dict
    targets: tuple
    operators: tuple
    widths: str
    expected_clean: bool
    expected_dirty: bool
    note: str


def cases(wires, Layout, variants):
    def artifact_program(family, label):
        alphabet, _, _, programs = variants(family, staged=True)
        operators = next(old for name, old, _ in programs if name == label)
        # Apply the adder's original three WTTs in sequence, avoiding a large
        # composed transducer while retaining the artifact's circuit.
        def stages(op):
            if op.command == "then":
                return tuple(stage for child in op.inputs for stage in stages(child))
            return (op,)
        return alphabet, tuple(stage for op in operators for stage in stages(op))

    def make(name, layout, family, variant, mapping, targets, widths, expected, note):
        alphabet, operators = artifact_program(family, variant)
        return Case(name, layout, alphabet, mapping, targets, operators, widths, *expected, note)

    bv = wires(("work", "ancilla"), cycle=("work",), suffix=("ancilla",))
    grover = wires(("work", "scratch", "last_work", "phase"), prefix=("work",),
                   cycle=("work", "scratch"), suffix=("last_work", "phase"), minimum=1)
    grover_mapping = {"work": "work", "scratch": "scratch", "last_work": "last_work", "phase": "scratch"}
    adder = wires(("carry_in", "b", "a", "last_b", "last_a", "carry_out"), prefix=("carry_in",),
                  cycle=("b", "a"), suffix=("last_b", "last_a", "carry_out"))
    adder_mapping = {role: "stop" if role == "last_b" else "wire" for role in adder.alphabet}
    qecc = wires(("data", "syndrome", "stop_syndrome"), prefix=("data",),
                 cycle=("syndrome", "data"), suffix=("stop_syndrome", "data", "syndrome"))
    qecc_mapping = {"data": "wire", "syndrome": "wire", "stop_syndrome": "stop"}
    # The first syndrome wire is unused, including the n=2 case where it
    # carries the staircase stop symbol.
    qecc_idle = Layout(("data", "idle", "idle_stop", "syndrome", "stop_syndrome"),
                       ({"data": 1}, {"idle": 2, "idle_stop": 4}, {"data": 3},
                        {"syndrome": 2, "stop_syndrome": 4}, {"data": 5},
                        {"syndrome": 6}, {}), frozenset({6}))
    qecc_idle_mapping = {**qecc_mapping, "idle": "wire", "idle_stop": "stop"}
    heisenberg = wires(("spin", "stop", "endpoint"), cycle=("spin",), suffix=("stop", "endpoint"))
    spin_mapping = {"spin": "wire", "stop": "stop", "endpoint": "wire"}

    return [
        make("bv", bv, "BV", "circuit", {"work": "work", "ancilla": "ancilla"},
             ("ancilla",), "n >= 0 work qubits", (True, False),
             "The artifact circuit starts after the preparation of the phase wire as |1>."),
        make("grover-direct-workspace", grover, "Grover", "direct", grover_mapping,
             ("scratch",), "n >= 3 search qubits", (True, True),
             "Select the intermediate scratch wires and leave the final phase wire as data."),
        make("grover-ccx-workspace", grover, "Grover", "CCX", grover_mapping,
             ("scratch",), "n >= 3 search qubits", (True, False),
             "The CCX cascade restores clean scratch but its phase can depend on dirty scratch."),
        make("grover-direct-all", grover, "Grover", "direct", grover_mapping,
             ("scratch", "phase"), "n >= 3 search qubits", (True, False),
             "Also select the artifact's final phase wire."),
        make("grover-ccx-all", grover, "Grover", "CCX", grover_mapping,
             ("scratch", "phase"), "n >= 3 search qubits", (True, False),
             "Select all scratch and phase wires in the artifact."),
        make("adder-carry-in", adder, "Adder", "circuit", adder_mapping,
             ("carry_in",), "n >= 1 bits per operand", (True, False),
             "The initial carry is restored at zero but can affect the arithmetic result."),
        make("adder-carry-out", adder, "Adder", "circuit", adder_mapping,
             ("carry_out",), "n >= 1 bits per operand", (False, False),
             "The carry-out wire is an intended output, included as a negative control."),
        make("qecc-syndromes", qecc, "QECC", "circuit", qecc_mapping,
             ("syndrome", "stop_syndrome"), "n >= 2 data qubits", (False, False),
             "The syndrome register is an intended output, including the unused first wire."),
        make("qecc-idle", qecc_idle, "QECC", "circuit", qecc_idle_mapping,
             ("idle", "idle_stop"), "n >= 2 data qubits", (True, True),
             "Select only the first syndrome wire, which is never acted on."),
        make("heisenberg-sweeps", heisenberg, "Hamiltonian", "three sweeps", spin_mapping,
             ("endpoint",), "n >= 2 spins", (False, False),
             "One artifact Trotter round. No workspace is declared, so the endpoint is a negative control."),
        make("heisenberg-rewritten", heisenberg, "Hamiltonian", "rewritten", spin_mapping,
             ("endpoint",), "n >= 2 spins", (False, False),
             "The optimized artifact circuit has the same candidate endpoint."),
    ]


def input_family(case, mode):
    """Use colors 2*r+b to retain role r and input bit b at every level."""
    rules = []
    for state, edges in enumerate(case.layout.edges):
        for role, child in edges.items():
            role_index = case.layout.alphabet.index(role)
            symbol = case.alphabet.index(case.role_symbols[role])
            if role in case.targets and mode == "plus":
                choices = [(0, NATIVE_PLUS, NATIVE_PLUS)]
            elif role in case.targets and mode == "clean":
                choices = [(0, NATIVE_ONE, NATIVE_ZERO)]
            else:
                choices = [(0, NATIVE_ONE, NATIVE_ZERO), (1, NATIVE_ZERO, NATIVE_ONE)]
            for bit, left, right in choices:
                rules.append([state, symbol, 2 * role_index + bit, [[child, left]], [[child, right]]])
    return {"states": len(case.layout.edges), "symbols": len(case.alphabet),
            "colors": 2 * len(case.layout.alphabet), "root": 0,
            "leaves": sorted(case.layout.accepting), "rules": rules}


def decode(value):
    *components, power = value
    scale = Fraction(2) ** (-(power // 2))
    result = swta.coefficient(c * scale for c in components)
    return result * INV_SQRT2 if power % 2 else result


def convert(graph, alphabet):
    rules = [{} for _ in range(graph["states"])]
    for q, symbol, color, left, right in graph["rules"]:
        rules[q][alphabet[symbol], color] = tuple(
            tuple((child, decode(weight)) for child, weight in form) for form in (left, right))
    return swta.Automaton(graph["root"], frozenset(graph["leaves"]), tuple(rules))


def hadamard_forms(left, right):
    """Combine the two linear forms, retaining zero terms for their structural domain."""
    left, right = dict(left), dict(right)
    targets = sorted(left.keys() | right.keys())
    return tuple(tuple((q, (left.get(q, ZERO) + sign * right.get(q, ZERO)) * INV_SQRT2)
                       for q in targets) for sign in (1, -1))


def rewrite(automaton, case, mode, *, project):
    rules = []
    for transitions in automaton.transitions:
        updated = {}
        for label, (left, right) in transitions.items():
            _, color = label
            role = case.layout.alphabet[color // 2]
            if role in case.targets:
                if project:
                    keep = color % 2 if mode == "basis" else 0
                    if keep == 0:
                        right = tuple((q, ZERO) for q, _ in right)
                    else:
                        left = tuple((q, ZERO) for q, _ in left)
                elif mode == "plus":
                    left, right = hadamard_forms(left, right)
            updated[label] = (left, right)
        rules.append(updated)
    return swta.Automaton(automaton.root, automaton.leaves, tuple(rules))


def encode(value):
    def rational(term):
        return int(term) if term.denominator == 1 else str(term)
    if isinstance(value, swta.Cyclotomic):
        return [rational(term) for term in value.terms]
    return rational(value)


def native_encode(value):
    components = swta.terms(value)
    denominator = max(Fraction(term).denominator for term in components)
    if denominator & (denominator - 1):
        raise ValueError("the artifact coefficient ring requires dyadic denominators")
    return [*(int(Fraction(term) * denominator) for term in components),
            2 * (denominator.bit_length() - 1)]


def native_graph(automaton, case):
    rows = []
    for state, transitions in enumerate(automaton.transitions):
        for (symbol, color), (left, right) in transitions.items():
            rows.append([state, case.alphabet.index(symbol), color,
                         [[q, native_encode(w)] for q, w in left],
                         [[q, native_encode(w)] for q, w in right]])
    return {"states": len(automaton.transitions), "symbols": len(case.alphabet),
            "colors": 2 * len(case.layout.alphabet), "root": automaton.root,
            "leaves": sorted(automaton.leaves), "rules": rows}


def export(path, automaton):
    rows = []
    for state, transitions in enumerate(automaton.transitions):
        for (symbol, color), (left, right) in sorted(transitions.items()):
            rows.append({"state": state, "symbol": symbol, "color": color,
                         "left": [[q, encode(w)] for q, w in left],
                         "right": [[q, encode(w)] for q, w in right]})
    path.write_text(json.dumps({"states": len(automaton.transitions), "root": automaton.root,
                                "leaves": sorted(automaton.leaves), "transitions": rows}) + "\n")
    if swta.load_json(path) != automaton:
        raise ValueError(f"{path}: exported automaton differs from the in-memory graph")


def size(automaton):
    return [len(automaton.transitions), sum(len(row) for row in automaton.transitions),
            sum(len(branch) for row in automaton.transitions for rule in row.values() for branch in rule)]


def verify(case, mode, Session, output):
    started = perf_counter()
    native_input = input_family(case, mode)
    input_aut = convert(native_input, case.alphabet)
    session = Session()
    initial = session.load(native_input, case.alphabet)
    result = session.apply(initial, *case.operators)
    session.dump(result)
    execute_start = perf_counter()
    events = session.run()
    execute_s = perf_counter() - execute_start
    raw = convert(events[-1], case.alphabet)
    actual = raw
    verify_start = perf_counter()
    domain = swta.domain_product(input_aut, actual, True)
    if domain is None:
        raise ValueError(f"{case.name}/{mode}: WTT changed the input domain")
    if mode == "plus":
        actual = rewrite(actual, case, mode, project=False)
    projected = rewrite(actual, case, mode, project=True)
    result = swta.check(actual, projected, equivalence=True)
    verification_s = perf_counter() - verify_start
    measured_total = perf_counter() - started

    # Also verify the converted output and projection with the independent
    # native implementation from the existing QFlow adapter.
    reference = Session()
    original = reference.load(events[-1], case.alphabet)
    reencoded = reference.load(native_graph(raw, case), case.alphabet)
    reference.equivalent(original, reencoded)
    a = reference.load(native_graph(actual, case), case.alphabet)
    b = reference.load(native_graph(projected, case), case.alphabet)
    reference.equivalent(a, b)
    conversion, native_result = (event["equivalent"] for event in reference.run())
    if not conversion or native_result != result.holds:
        raise ValueError(f"{case.name}/{mode}: general and native equivalence disagree")
    folder = output / case.name / mode
    folder.mkdir(parents=True, exist_ok=True)
    for name, automaton in (("input", input_aut), ("output", actual), ("projection", projected)):
        export(folder / (name + ".json"), automaton)
    record = {"mode": mode, "holds": result.holds, "strategy": result.strategy,
              "input_size": size(input_aut), "output_size": size(actual),
              "projection_size": size(projected), "domain_states": len(domain[0]),
              "execute_s": execute_s, "verification_s": verification_s,
              "entailment_s": (result.domain_ns + result.invariant_ns) / 1e9,
              "total_s": measured_total, "inclusion": asdict(result), "native_agrees": True,
              "execution_steps": events[:-1]}
    (folder / "result.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qflow-root", type=Path, default=HERE / "qflow")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--case", action="append")
    args = parser.parse_args()
    qflow_root = args.qflow_root.resolve()
    sys.path.insert(0, str(qflow_root))
    from qflow import Layout, Session, wires
    from benchmarks import variants

    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    suite = cases(wires, Layout, variants)
    if args.case and set(args.case) - {case.name for case in suite}:
        parser.error("unknown case ID")
    selected = [case for case in suite if not args.case or case.name in args.case]
    def digest(path):
        return sha256(path.read_bytes()).hexdigest()
    manifest = {"upstream": "https://github.com/QuantumFIT/AutoQ-Para",
                "commit": "e3a4718166069086a4923b48dfda7ae2f944a72e",
                "adapter_sha256": {name: digest(qflow_root / name) for name in
                                   ("qflow.py", "benchmarks.py", "native/runner.cpp", "native/equivalence.hpp")},
                "runner_sha256": digest(qflow_root / ".autoq/qflow"),
                "inclusion_sha256": digest(Path(swta.__file__)),
                "cases": [{"case": case.name, "widths": case.widths, "targets": case.targets,
                           "note": case.note, "roles": case.layout.alphabet, "role_symbols": case.role_symbols,
                           "layout_edges": case.layout.edges, "layout_accepting": sorted(case.layout.accepting),
                           "color_map": {str(2 * i + b): {"role": role, "input_bit": b}
                                         for i, role in enumerate(case.layout.alphabet) for b in (0, 1)},
                           "expected_clean": case.expected_clean, "expected_dirty": case.expected_dirty}
                          for case in selected]}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    rows = []
    for case in selected:
        checks = []
        for mode in ("clean", "basis", "plus"):
            print(case.name, mode, end=" ", flush=True)
            result = verify(case, mode, Session, output)
            checks.append(result)
            print(result["holds"], f"{result['total_s']:.6f}s", flush=True)
        clean = checks[0]["holds"]
        dirty = checks[1]["holds"] and checks[2]["holds"]
        row = {"case": case.name, "widths": case.widths, "targets": case.targets, "note": case.note,
               "expected_clean": case.expected_clean, "expected_dirty": case.expected_dirty,
               "clean": clean, "dirty": dirty, "checks": checks}
        rows.append(row)
        (output / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")
    if any((row["clean"], row["dirty"]) != (row["expected_clean"], row["expected_dirty"]) for row in rows):
        raise SystemExit("Unexpected verification result. See summary.json.")


if __name__ == "__main__":
    main()
