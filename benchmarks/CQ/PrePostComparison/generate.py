"""Build native pre/post fixtures from the pinned IRENE inputs and independent specifications.

Only the reference side is used to define expected outputs. No candidate-side
amplitudes enter the specification. Both tools run their own verification.
"""
import argparse
from collections import defaultdict
from copy import copy
from fractions import Fraction as F
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / "outputs/irene-hqbricks-cq"))
from channel import Circuit, ONE, ORDER, add, multiply, phase, sqrt2_power
from compare import autoq_program, hqbricks_input


def prepare(operations, width):
    """Construct the specification ket from a short reference preparation."""
    vec = {0: ONE}
    for op, *args in operations:
        mask = 1 << (width - 1 - args[0])
        result = defaultdict(tuple)
        for basis, amplitude in vec.items():
            if op == "h":
                term = multiply(amplitude, sqrt2_power(-1))
                low = basis & ~mask
                result[low] = add(result[low], term)
                result[low | mask] = add(result[low | mask], multiply(term, phase(16 if basis & mask else 0)))
                continue
            if op == "z":
                if basis & mask:
                    amplitude = multiply(amplitude, phase(16))
                result[basis] = amplitude
                continue
            if op == "x":
                basis ^= mask
            elif op == "cz":
                if basis & mask and basis & (1 << (width - 1 - args[1])):
                    amplitude = multiply(amplitude, phase(16))
            elif op == "cx" and basis & mask:
                basis ^= 1 << (width - 1 - args[1])
            elif op == "p" and basis & mask:
                amplitude = multiply(amplitude, phase(int(args[1] * ORDER)))
            elif op not in ("p", "cx", "cz"):
                raise ValueError(op)
            result[basis] = amplitude
        vec = {basis: a for basis, a in result.items() if a}
    return {format(basis, f"0{width}b"): a for basis, a in vec.items()}


def term(value):
    if not value:
        return "0"
    terms = []
    for power, weight in value:
        assert power % 4 == 0
        factor = ("1", "eipi(1/4)", "i", "eipi(3/4)")[power // 4]
        terms.append(f"({weight})*{factor}")
    return "+".join(terms)


class Specification:
    def __init__(self, width, bit_count, selectors, outputs, symbolic):
        self.width = width
        self.bit_count = bit_count
        self.selectors = selectors
        self.outputs = outputs
        self.symbolic = symbolic
        self.rules = []
        self.cache = {}
        self.constants = {}

    def node(self, transitions):
        key = tuple(transitions)
        if key not in self.cache:
            state = f"s{len(self.cache)}"
            self.cache[key] = state
            for label, color, children in transitions:
                self.rules.append(f"[{label},{color}]{children} -> {state}")
        return self.cache[key]

    @lru_cache(None)
    def quantum(self, depth, entries, color):
        if depth == self.width:
            value = entries[0][1] if entries else ()
            label = "0"
            if value:
                if value not in self.constants:
                    self.constants[value] = f"v{len(self.constants)}"
                label = self.constants[value]
                if self.symbolic:
                    label = f"a*{label}"
            return self.node([(label, color, "")])
        children = [self.quantum(depth + 1, tuple((s[1:], v) for s, v in entries if s[0] == bit), color)
                    for bit in "01"]
        return self.node([(depth + 1, color, "(" + ",".join(children) + ")")])

    @lru_cache(None)
    def stem(self, depth, entries, color, ket):
        if depth == self.bit_count:
            return self.quantum(0, ket if entries else (), color)
        transitions = []
        if depth in self.outputs:
            i = self.outputs.index(depth)
            for bit in "01":
                subset = tuple(s for s in entries if s[i] == bit)
                child = self.stem(depth + 1, subset, color, ket)
                transitions.append((bit, color, f"({child})"))
        else:
            child = self.stem(depth + 1, entries, color, ket)
            transitions.append(("0", color, f"({child})"))
        return self.node(transitions)

    def render(self, configurations):
        roots = []
        for i, (ket, allowed) in enumerate(configurations):
            color = 1 << i
            child = self.stem(self.selectors, tuple(allowed), color, tuple(ket.items()))
            if self.selectors:
                selector = format(i, f"0{self.selectors}b")
                for bit in selector[:0:-1]:
                    child = self.node([(bit, color, f"({child})")])
                roots.append((selector[0], color, f"({child})"))
            else:
                assert len(configurations) == 1
                root = child
        if roots:
            root = self.node(roots)
        constants = [f"{name} := {term(value)}" for value, name in self.constants.items()]
        return "\n".join(["Constants", *constants, f"Root States {root}", "Transitions", *self.rules]) + "\n"


def probes(inputs, refs):
    if not inputs:
        return [("zero", [])]
    q, r = inputs[0], refs[0]
    states = [("0", []), ("1", [("x", q)]), ("+", [("h", q)]),
              ("-", [("h", q), ("z", q)]), ("+i", [("h", q), ("p", q, F(1,4))]),
              ("Bell", [("h", r), ("cx", r, q)])]
    if len(inputs) == 2:
        a, b = inputs
        states += [("01", [("x", b)]), ("11", [("x", a), ("x", b)]),
                   ("entangled", [("h", a), ("cx", a, b)]),
                   ("two-Bell", [("h", refs[0]), ("cx", refs[0], a),
                                 ("h", refs[1]), ("cx", refs[1], b)])]
    return states


def target(name, outputs):
    if name in ("teleportation-identity", "teleportation-chain"):
        return []
    if name == "teleportation-qubit-reuse":
        return [("h", outputs[1]), ("cx", outputs[1], outputs[2])]
    if name == "remote-cnot":
        return [("cx", *outputs)]
    if name in ("logical-t-teleportation", "repetition-qec"):
        a, b, c = outputs
        return [("cx", a, b), ("cx", a, c)] + ([("p", a, F(1,8))] if name.startswith("logical") else [])
    if name == "magic-ty-injection":
        q = outputs[0]
        return [("p", q, F(3,4)), ("h", q), ("p", q, F(1,8)), ("h", q), ("p", q, F(1,4))]
    if name == "dynamic-ghz":
        return [("h", outputs[0])] + [("cx", outputs[0], i) for i in outputs[1:]]
    raise ValueError(name)


def inverse(ops):
    return [("p", args[0], -args[1] % 1) if op == "p" else (op, *args)
            for op, *args in reversed(ops)]


def remap(ops, outputs, inputs):
    mapping = dict(zip(inputs, outputs))
    return [tuple(mapping.get(x, x) if isinstance(x, int) else x for x in op) for op in ops]


def shift_bits(ops, offset):
    def shift_expr(expr):
        op, *args = expr
        if op == "bit":
            return (op, args[0] + offset)
        if op == "literal":
            return expr
        return (op, *(shift_expr(a) for a in args))
    out = []
    for op, *args in ops:
        if op == "if":
            expr, yes, no = args
            out.append((op, shift_expr(expr), shift_bits(yes, offset), shift_bits(no, offset)))
        elif op == "set":
            out.append((op, args[0] + offset, args[1]))
        elif op == "measure":
            out.append((op, args[0], args[1] + offset))
        else:
            out.append((op, *args))
    return out


def operands(op):
    """Classical and quantum registers read or written by an operation."""
    name, *args = op
    if name == "if":
        from compare import reads
        bits, qubits = reads(args[0]), set()
        for child in args[1] + args[2]:
            b, q = operands(child)
            bits.update(b)
            qubits.update(q)
        return bits, qubits
    if name == "set":
        return {args[0]}, set()
    if name == "measure":
        return {args[1]}, {args[0]}
    return set(), set(args[:1] if name == "p" else args)


def cleanup(circuit, retained, inputs):
    """Reset dead measured wires and clear dead bits after their last use."""
    last_q = {}
    for i, op in enumerate(circuit.operations):
        for q in operands(op)[1]:
            last_q[q] = i
    ops = []
    for i, op in enumerate(circuit.operations):
        ops.append(op)
        if op[0] == "measure" and op[1] not in retained and last_q[op[1]] == i:
            ops.append(("if", ("bit", op[2]), [("x",op[1])], []))
    remaining = sorted((set(last_q) | set(inputs)) - set(retained))
    remaining = [q for q in remaining if q not in last_q or circuit.operations[last_q[q]][0] != "measure"]
    if remaining:
        scratch = circuit.bit_count
        circuit.bit_count += 1
        for q in remaining:
            ops += [("measure", q, scratch), ("if", ("bit", scratch), [("x",q)], [])]
    return ops


def clear_dead_bits(ops, selectors):
    last_use = {}
    for i, op in enumerate(ops):
        for bit in operands(op)[0]:
            if bit >= selectors:
                last_use[bit] = i
    out = []
    for i, op in enumerate(ops):
        out.append(op)
        for bit in sorted(operands(op)[0]):
            if last_use.get(bit) == i:
                out.append(("set", bit, False))
    return out


def support_check(states, selectors, outputs, allowed, flag):
    """Compile a deterministic decision tree for a set of allowed bit strings."""
    def test(bits, words):
        if not words:
            return [("set", flag, True)]
        if not bits or len(words) == 2 ** len(bits):
            return []
        left = [word[1:] for word in words if word[0] == "0"]
        right = [word[1:] for word in words if word[0] == "1"]
        return [("if", ("bit", bits[0]), test(bits[1:], right), test(bits[1:], left))]
    selector_bits = list(range(selectors))
    def select(index, depth):
        if depth == selectors:
            return test(outputs, allowed[states[index][0]]) if index < len(states) else []
        return [("if", ("bit", selector_bits[depth]), select(2*index+1, depth+1), select(2*index, depth+1))]
    return select(0, 0)


def write_case(folder, circuit, inputs, states, target_ops, allowed=None, symbolic=False):
    folder.mkdir(parents=True, exist_ok=True)
    width = circuit.qubit_count
    qout = [i for kind, i in circuit.output if kind == "quantum"]
    cout = [i for kind, i in circuit.output if kind == "classical"]
    retained = qout + list(circuit.references) if not cout else []
    selectors = (len(states) - 1).bit_length()
    pre, post, jobs = [], [], []
    for label, prep in states:
        pre.append((prepare(prep, width), [""]))
        if allowed is None:
            goal = remap(prep, qout, inputs) + target_ops
            expected = [""]
        else:
            goal = []
            expected = allowed[label]
        post.append((prepare(goal, width), [""]))
        jobs.append(dict(name=label, prep=prep, undo=inverse(goal), allowed=expected))
    native = copy(circuit)
    native.operations = list(circuit.operations)
    native.operations = shift_bits(cleanup(native, retained, inputs), selectors)
    native.bit_count += selectors
    if cout:
        flag = native.bit_count
        native.bit_count += 1
        native.operations += support_check(states, selectors, [x + selectors for x in cout], allowed, flag)
        native.operations += [("if", ("bit", flag), [("x", 0)], [])]
    native.operations = clear_dead_bits(native.operations, selectors)
    pre_spec = Specification(width, native.bit_count, selectors, [], False)
    post_spec = Specification(width, native.bit_count, selectors, [], symbolic)
    (folder / "pre.slsta").write_text(pre_spec.render(pre))
    (folder / "post.slsta").write_text(post_spec.render(post))
    (folder / "program.qasm").write_text(autoq_program(native))
    hq = json.loads(hqbricks_input(circuit))
    hq.update(probes=jobs, qout=retained, cout=cout)
    (folder / "hq.json").write_text(json.dumps(hq, default=str) + "\n")


def lower(binary, source, case, side):
    data = json.loads(subprocess.check_output([binary, source]))
    c = Circuit(data, case, side)
    inputs = [op[2] for op in c.operations[:2 * len(c.references)] if op[0] == "cx"]
    c.operations = c.operations[2 * len(c.references):]
    return c, inputs


def reference_support(circuit):
    """Compute the support of the unitary reference's terminal readout only."""
    gates = []
    measurements = {}
    operations = iter(circuit.operations)
    for op in operations:
        if op[0] == "measure":
            source, history = op[1:]
            assign = next(operations)
            dest = assign[2][0][1]
            assert assign == ("if", ("bit", history), [("set", dest, True)], [("set", dest, False)])
            measurements[dest] = source
        elif op[0] in ("set","if") and not measurements:
            assert op[0]=="set" or op[1]==("literal",False)
        else:
            assert not measurements, "Reference readout must be terminal"
            gates.append(op)
    outputs = [measurements[i] for kind, i in circuit.output]
    return sorted({"".join(basis[i] for i in outputs) for basis in prepare(gates, circuit.qubit_count)})


def exact_qpe(n, output):
    """Little-endian eigenvalue register E, followed by the phase register C."""
    from types import SimpleNamespace
    scratch = 2*n
    c = SimpleNamespace(qubit_count=2*n+1, bit_count=n, references=(),
                        output=[("classical", i) for i in range(n)], operations=[])
    def controlled_phase(a, b, power):
        if power == 1:
            return [("cz", a, b)]
        if power == 2:
            return [("p", a, F(1,8)), ("p", b, F(1,8)), ("cx", a,b),
                    ("p", b, F(7,8)), ("cx", a,b)]
        return [("ccx",a,b,scratch), ("p", scratch, F(1,8)), ("ccx",a,b,scratch)]
    c.operations = [("h", n+i) for i in range(n)]
    for i in range(n):
        for j in range(n-i):
            c.operations += controlled_phase(n+i, j, n-i-j)
    qft = []
    for i in reversed(range(n)):
        qft.append(("h", n+i))
        for j in range(i):
            qft += controlled_phase(n+i-j-1, n+i, j+2)
    qft += [("swap", n+i, 2*n-1-i) for i in range(n//2)]
    c.operations += inverse(qft)
    c.operations += [("measure", n+i,i) for i in range(n)]
    states = [(format(j,f"0{n}b")[::-1], [("x",i) for i in range(n) if (j>>i)&1]) for j in range(2**n)]
    write_case(output / f"hqbricks-exact-qpe-n{n}", c, list(range(n)), states, [],
               {label: [label] for label, _ in states}, True)


def parallel_teleportation(n, output):
    from types import SimpleNamespace
    inputs = list(range(n))
    alice = list(range(n,2*n))
    bob = list(range(2*n,3*n))
    ref = list(range(3*n,4*n))
    program = [("h",i) for i in alice] + [("cx",i,j) for i,j in zip(alice,bob)]
    program += [("cx",i,j) for i,j in zip(inputs,alice)] + [("h",i) for i in inputs]
    program += [("measure",i,j) for j,i in enumerate(inputs+alice)]
    program += [("if",("bit",i+n),[("x",q)],[]) for i,q in enumerate(bob)]
    program += [("if",("bit",i),[("z",q)],[]) for i,q in enumerate(bob)]
    c = SimpleNamespace(qubit_count=4*n,bit_count=2*n,references=tuple(ref),
                        output=[("quantum",q) for q in bob],operations=program)
    states = [("zero",[]),("ones",[("x",q) for q in inputs]),
              ("plus",[("h",q) for q in inputs]),
              ("phase",[("h",q) for q in inputs]+[("p",q,F(1,4)) for q in inputs]),
              ("cat",[("h",0)]+[("cx",0,q) for q in inputs[1:]]),
              ("Bell",[("h",r) for r in ref]+[("cx",r,q) for r,q in zip(ref,inputs)])]
    write_case(output / f"hqbricks-teleportation-n{n}", c, inputs, states, [])


def run(args):
    for n in (2,4):
        parallel_teleportation(n, args.output)
    for n in (1,2,3):
        exact_qpe(n, args.output)
    for suite in ("openqasm3-programs", "qubit-reuse", "caqr"):
        base = args.irene / "benchmarks" / suite
        for case in tomllib.loads((base / "manifest.toml").read_text())["case"]:
            name = case["id"].removeprefix("openqasm3-")
            family = Path(case["right"]).parent.name
            if suite == "caqr" and case["suite"] == "official-generated-no-reuse":
                continue
            if family in ("rus-identity", "ipe-gate-fusion", "amplitude-damping-reuse",
                          "inverse-qft", "mbqc-rotation-chain"):
                continue
            c, inputs = lower(args.lower, base / case["right"], case, 1)
            states = probes(inputs, c.references)
            allowed = None
            if suite != "openqasm3-programs":
                ref, _ = lower(args.lower, base / case["left"], case, 0)
                allowed = {"zero": reference_support(ref)}
            elif family == "teleportation-pauli-frame":
                states = states[:5]
                allowed = {name: [name] if name in ("0","1") else ["0","1"] for name, _ in states}
            goal = target(family, [i for kind,i in c.output]) if allowed is None else []
            symbolic = allowed is not None or family in ("repetition-qec", "logical-t-teleportation",
                "teleportation-qubit-reuse")
            write_case(args.output / name, c, inputs, states, goal, allowed, symbolic)
            print(name, len(states), len(allowed["zero"]) if allowed and "zero" in allowed else "", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("irene", "lower"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--output", type=Path, default=ROOT/"cases")
    args = parser.parse_args()
    run(args)
