"""Exact comparison of observable Choi states produced by the two CQ executors."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
import re

ORDER = 32
DEGREE = ORDER // 2
ONE = ((0, F(1)),)


class Unsupported(ValueError):
    pass


def canonical(values):
    return tuple(sorted((power, value) for power, value in values.items() if value))


def phase(exponent, weight=F(1)):
    power = exponent % ORDER
    return ((power % DEGREE, weight if power < DEGREE else -weight),) if weight else ()


def add(left, right):
    values = defaultdict(F, left)
    for power, coef in right:
        values[power] += coef
    return canonical(values)


def multiply(left, right):
    values = defaultdict(F)
    for (i, a), (j, b) in product(left, right):
        key, weight = phase(i + j, a * b)[0]
        values[key] += weight
    return canonical(values)


def times(left, right):
    return tuple((i, a * right) for i, a in left if a * right)


def conjugate(value):
    result = ()
    for power, coef in value:
        result = add(result, phase(-power, coef))
    return result


def sqrt2_power(power):
    scalar = F(2) ** (power // 2)
    if power % 2 == 0:
        return times(ONE, scalar)
    return add(phase(ORDER // 8, scalar), phase(-ORDER // 8, scalar))


def angle(expr):
    """Return (constant rational part, rational coefficient of pi)."""
    op, *args = expr
    if op == "r":
        return F(args[0]), F(0)
    if op == "const" and args[0] in ("Pi", "Tau"):
        return F(0), F(1 if args[0] == "Pi" else 2)
    if op == "neg":
        a, b = angle(args[0])
        return -a, -b
    if op in ("+", "-", "*", "/"):
        a, b = angle(args[0])
        c, d = angle(args[1])
        if op == "+":
            return a + c, b + d
        if op == "-":
            return a - c, b - d
        if op == "*" and not (b and d):
            return a * c, a * d + b * c
        if op == "/" and not d and c:
            return a / c, b / c
    raise Unsupported("Gate angle must be a rational multiple of pi.")


def register_map(registers):
    return {(ident, index): slot for slot, (ident, index) in enumerate(
        (ident, index) for ident, _, width in registers for index in range(width))}


class Circuit:
    """Flatten declared inputs/outputs and retain an independent bit per measurement."""

    def __init__(self, program, case, side):
        self.quantum = register_map(program["qubits"])
        self.classical = register_map(program["bits"])
        self.touched = set()
        self.bit_count = len(self.classical)
        self.qubit_count = len(self.quantum)
        self.operations = []
        for left_right in case.get("input_pairs", []):
            kind, index = self.endpoint(program, left_right.split("=")[side])
            if kind != "quantum":
                raise Unsupported("Arbitrary classical inputs are outside this adapter.")
            reference = self.qubit_count
            self.qubit_count += 1
            self.touched.update((index, reference))
            self.operations += [("h", reference), ("cx", reference, index)]
        self.references = tuple(range(len(self.quantum), self.qubit_count))
        self.operations += self.block(program["body"])
        self.output = []
        for pair in case["output_pairs"]:
            first, second = pair.split("=")
            kind, index = self.endpoint(program, (first, second)[side])
            if kind == "quantum" and first.split(":")[0] != second.split(":")[0]:
                dest = self.fresh()
                self.operations.append(("measure", index, dest))
                kind, index = "classical", dest
            self.output.append((kind, index))
        if self.qubit_count > 62:
            raise Unsupported("Choi basis indexing exceeds 62 qubits.")

    def endpoint(self, program, name):
        match = re.fullmatch(r"(quantum|classical):([^\[]+)\[(\d+)\]", name)
        if not match:
            raise Unsupported(f"Unknown endpoint: {name}")
        kind, name, subscript = match.groups()
        registers, mapping = (program["qubits"], self.quantum) if kind == "quantum" else (program["bits"], self.classical)
        ident = next(ident for ident, label, _ in registers if name == label)
        return kind, mapping[ident, int(subscript)]

    def fresh(self):
        index = self.bit_count
        self.bit_count += 1
        return index

    def boolean(self, expr):
        op, *args = expr
        if op == "bit":
            return ("bit", self.classical[tuple(args[0])])
        if op == "literal":
            return ("literal", args[0])
        return (op, *(self.boolean(a) for a in args))

    def block(self, body):
        locals_, instructions = body
        out = []
        for ident, _, width in locals_:
            for subscript in range(width):
                key = (ident, subscript)
                if key not in self.classical:
                    self.classical[key] = self.fresh()
                out.append(("set", self.classical[key], False))
        for op, *args in instructions:
            if op == "scope":
                out += self.block(args[0])
            elif op == "assign":
                target, expr = args
                dest = self.classical[tuple(target)]
                out.append(("if", self.boolean(expr), [("set", dest, True)], [("set", dest, False)]))
            elif op == "measure":
                q, target = args
                source = self.quantum[tuple(q)]
                self.touched.add(source)
                dest, history = self.classical[tuple(target)], self.fresh()
                out += [("measure", source, history),
                        ("if", ("bit", history), [("set", dest, True)], [("set", dest, False)])]
            elif op == "reset":
                q = self.quantum[tuple(args[0])]
                if q in self.touched:
                    history = self.fresh()
                    out += [("measure", q, history), ("if", ("bit", history), [("x", q)], [])]
            elif op == "if":
                expr, yes, no = args
                out.append(("if", self.boolean(expr), self.block(yes), self.block(no)))
            elif op == "gate":
                gate, operands, parameters = args
                q = [self.quantum[tuple(item)] for item in operands]
                self.touched.update(q)
                out += self.gate(gate, q, parameters)
            else:
                raise Unsupported(f"Unknown instruction: {op}")
        return out

    @staticmethod
    def gate(gate, q, parameters):
        def phase_gate(i, turn):
            return [] if turn % 1 == 0 else [("p", i, turn % 1)]
        if not parameters:
            if gate in ("H","X","Z","Cx","Cz","Ccx","Swap"):
                return [(gate.lower(), *q)]
            if gate in ("S","Sdg","T","Tdg"):
                return phase_gate(q[0], {"S":F(1,4), "Sdg":F(-1,4), "T":F(1,8), "Tdg":F(-1,8)}[gate])
            if gate in ("Y","Cy"):
                return phase_gate(q[-1], F(-1,4)) + [("x",*q) if gate == "Y" else ("cx",*q)] + phase_gate(q[-1], F(1,4))
            if gate == "Ccz":
                return [("h",q[-1]), ("ccx",*q), ("h",q[-1])]
        if len(parameters) == 1 and gate in ("P","Rz","Rx","Ry","Cp","Crz","Crx","Cry"):
            constant, pi = angle(parameters[0])
            if constant:
                raise Unsupported("Gate angle has a nonzero rational part.")
            turn = pi / 2
            if gate in ("P","Rz"):
                return phase_gate(q[0], turn)
            if gate in ("Rx","Ry"):
                rotate = [("h",q[0])] + phase_gate(q[0], turn) + [("h",q[0])]
                return (phase_gate(q[0], F(-1,4)) + rotate + phase_gate(q[0], F(1,4))) if gate == "Ry" else rotate
            control, target = q
            extra = phase_gate(control, -turn / 2) if gate != "Cp" else []
            rotate = (extra + phase_gate(control, turn / 2) + phase_gate(target, turn / 2)
                      + [("cx",*q)] + phase_gate(target,-turn / 2) + [("cx",*q)])
            if gate in ("Crx","Cry"):
                rotate = [("h",target)] + rotate + [("h",target)]
            if gate == "Cry":
                rotate = phase_gate(target,F(-1,4)) + rotate + phase_gate(target,F(1,4))
            return rotate
        raise Unsupported(f"Gate outside comparison adapter: {gate}")


def observable(circuit, worlds):
    """Exact partial trace, indexed by classical output and ordered Choi coordinates."""
    quantum = circuit.references + tuple(index for kind,index in circuit.output if kind == "quantum")
    classical = tuple(index for kind,index in circuit.output if kind == "classical")
    garbage = sorted(set(range(circuit.qubit_count)) - set(quantum))
    density = {}
    trace = ()
    for bits, amplitudes in worlds.items():
        label = tuple(bits[index] for index in classical)
        groups = defaultdict(list)
        for basis, ampl in amplitudes.items():
            def select(positions):
                result = 0
                for pos in positions:
                    result = (result << 1) | ((basis >> (circuit.qubit_count - 1 - pos)) & 1)
                return result
            if ampl:
                groups[select(garbage)].append((select(quantum), ampl))
        for vector in groups.values():
            for (i,a), (j,b) in product(vector, repeat=2):
                key = label, i, j
                entry = multiply(a, conjugate(b))
                if i == j:
                    trace = add(trace, entry)
                density[key] = add(density.get(key, ()), entry)
    if trace != ONE:
        raise ValueError(f"Observable Choi trace should be exactly 1, got {trace}")
    return {key: value for key,value in density.items() if value}
