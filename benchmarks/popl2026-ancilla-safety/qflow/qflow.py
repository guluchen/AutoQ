"""QFlow: a Python circuit DSL targeting finite weighted tree transducers."""
from dataclasses import dataclass
from fractions import Fraction
from functools import wraps
from itertools import product
import json
from pathlib import Path
import subprocess


@dataclass(frozen=True)
class Exact:
    """A dyadic polynomial in w = exp(i*pi/4), where w**4 = -1."""

    parts: tuple

    def __add__(self, other):
        other = exact(other)
        return Exact(tuple(a + b for a, b in zip(self.parts, other.parts)))

    __radd__ = __add__

    def __neg__(self):
        return Exact(tuple(-value for value in self.parts))

    def __sub__(self, other):
        return self + -exact(other)

    def __mul__(self, other):
        other = exact(other)
        result = [0] * 4
        for (i, a), (j, b) in product(enumerate(self.parts), enumerate(other.parts)):
            degree = i + j
            result[degree % 4] += a * b * (1 if degree < 4 else -1)
        return Exact(tuple(result))

    __rmul__ = __mul__

    def __bool__(self):
        return any(self.parts)

    def encode(self):
        denominator = max(Fraction(value).denominator for value in self.parts)
        if denominator & (denominator - 1):
            raise ValueError('coefficient is outside the exact dyadic ring')
        return (*[int(value * denominator) for value in self.parts], 2 * (denominator.bit_length() - 1))


def exact(value):
    if isinstance(value, Exact):
        return value
    if isinstance(value, (int, Fraction)):
        return Exact((value, 0, 0, 0))
    raise TypeError('use integers, fractions, or phase(k) for exact coefficients')


def phase(k):
    """Return exp(i*pi*k/4)."""
    if not isinstance(k, int):
        raise TypeError('phase(k) takes an integer multiple of pi/4')
    k %= 8
    return Exact(tuple((1 if k < 4 else -1) if i == k % 4 else 0 for i in range(4)))


ZERO, ONE = exact(0), exact(1)
INV_SQRT2 = Fraction(1, 2) * (phase(1) - phase(3))
IDENTITY = ((ONE, ZERO), (ZERO, ONE))


@dataclass(frozen=True)
class Gate:
    matrix: tuple
    target: int
    controls: tuple = ()


def X(q):
    return Gate(((ZERO, ONE), (ONE, ZERO)), q)


def H(q):
    return Gate(((INV_SQRT2, INV_SQRT2), (INV_SQRT2, -INV_SQRT2)), q)


def S(q):
    return Gate(((ONE, ZERO), (ZERO, phase(2))), q)


def Sdg(q):
    return Gate(((ONE, ZERO), (ZERO, phase(-2))), q)


def Rz(q, half_angle):
    return Gate(((phase(-half_angle), ZERO), (ZERO, phase(half_angle))), q)


def sqrtX(q, *, inverse=False):
    i = phase(-2 if inverse else 2)
    same = Fraction(1, 2) * (ONE + i)
    flip = Fraction(1, 2) * (ONE - i)
    return Gate(((same, flip), (flip, same)), q)


def controlled(gate, *controls):
    return Gate(gate.matrix, gate.target, (*gate.controls, *controls))


def CX(control, target):
    return controlled(X(target), control)


def CCX(control1, control2, target):
    return controlled(X(target), control1, control2)


@dataclass(frozen=True)
class Operator:
    alphabet: tuple
    command: str
    data: tuple
    inputs: tuple = ()


def _encode_form(form, states):
    if len({state for state, _ in form}) != len(form):
        raise ValueError('combine repeated terms in a linear form, leaving an explicit 0 term if needed')
    return _vector((states[state], *exact(coef).encode()) for state, coef in form)


def _vector(items):
    items = tuple(items)
    return (len(items), *items)


def _tokens(value):
    if isinstance(value, (list, tuple)):
        return ' '.join(_tokens(item) for item in value)
    return str(value)


def term(state, weight=1):
    return state, weight


def _alphabet(roles):
    roles = tuple(roles)
    if not roles or len(set(roles)) != len(roles):
        raise ValueError('the role alphabet must be nonempty and contain unique names')
    return roles


def transducer(alphabet, *, root, leaves, rules, _layered=False):
    """Write a WTT directly. Each rule contains (LL, LR, RL, RR) linear forms."""
    alphabet = _alphabet(alphabet)
    leaves = tuple(leaves)
    if not _layered:
        rules = {key: tuple(tuple(form) for form in forms) for key, forms in rules.items()}
        if any(len(forms) != 4 for forms in rules.values()):
            raise ValueError('a WTT rule has four input/output branch forms')
        # A discarded input branch can still carry acceptance obligations.
        # A zero-weight identity call retains them without changing any amplitudes.
        guard = object()
        guarded = False
        for key, (ll, lr, rl, rr) in rules.items():
            if not (ll or lr) or not (rl or rr):
                raise ValueError('a defined WTT rule needs a term for each output branch')
            if not (ll or rl):
                ll = (term(guard, 0),)
                guarded = True
            if not (lr or rr):
                rr = (term(guard, 0),)
                guarded = True
            rules[key] = ll, lr, rl, rr
        if guarded:
            leaves += (guard,)
            for role in alphabet:
                rules[guard, role] = (term(guard),), (), (), (term(guard),)
    names = dict.fromkeys((root, *leaves))
    for (source, _), forms in rules.items():
        names[source] = None
        if len(forms) != 4 or not (forms[0] or forms[1]) or not (forms[2] or forms[3]):
            raise ValueError('a defined WTT rule needs a term for each output branch')
        for form in forms:
            names.update(dict.fromkeys(state for state, _ in form))
    states = {name: i for i, name in enumerate(names)}
    rows = [(states[source], alphabet.index(role), *(_encode_form(form, states) for form in forms))
            for (source, role), forms in rules.items()]
    return Operator(alphabet, 'wtt', (len(states), len(alphabet), states[root],
                                     _vector(states[state] for state in leaves), _vector(rows)))


@dataclass(frozen=True)
class Layout:
    """Wire words prefix + cycle* + suffix, with named qubit roles."""

    alphabet: tuple
    edges: tuple
    accepting: frozenset


def wires(alphabet, *, prefix=(), cycle=(), suffix=(), minimum=0):
    alphabet = _alphabet(alphabet)
    prefix, cycle, suffix = map(tuple, (prefix, cycle, suffix))
    if minimum < 0 or (minimum and not cycle):
        raise ValueError('minimum must be nonnegative and requires a nonempty cycle')
    prefix += cycle * minimum
    for role in prefix + cycle + suffix:
        if role not in alphabet:
            raise ValueError(f'unknown wire role {role!r}')
    loop = len(prefix)
    edges = {}
    for index, role in enumerate(prefix + cycle):
        target = loop if cycle and index + 1 == loop + len(cycle) else index + 1
        edges.setdefault((index, role), set()).add(target)
    current = loop
    for offset, role in enumerate(suffix, start=loop + len(cycle) + 1):
        edges.setdefault((current, role), set()).add(offset)
        current = offset
    initial = frozenset({0})
    states = [initial]
    number = {initial: 0}
    accepting = set()
    deterministic = []
    for state in states:
        if current in state:
            accepting.add(number[state])
        row = {}
        for role in alphabet:
            targets = frozenset(q for pos in state for q in edges.get((pos, role), ()))
            if not targets:
                continue
            if targets not in number:
                number[targets] = len(states)
                states.append(targets)
            row[role] = number[targets]
        deterministic.append(row)
    return Layout(alphabet, tuple(deterministic), frozenset(accepting))


def scan(layout, initial, branch):
    """Compile a finite-memory wire pass. branch(memory, role, output_bit)
    yields (input_bit, next_memory, weight) terms for that output branch.
    """
    root = (0, initial)
    queue = [root]
    seen = {root}
    leaves, rules = [], {}
    for state in queue:
        position, memory = state
        if position in layout.accepting:
            leaves.append(state)
        for role, successor in layout.edges[position].items():
            forms = [[], [], [], []]
            for output in (0, 1):
                for source, updated, weight in branch(memory, role, output):
                    if source not in (0, 1):
                        raise ValueError('a branch must read input bit 0 or 1')
                    target = (successor, updated)
                    if target not in seen:
                        if len(seen) >= 10000:
                            raise ValueError('scan exceeded 10000 states. Use finite branch memory')
                        seen.add(target)
                        queue.append(target)
                    forms[2 * output + source].append(term(target, weight))
            rules[state, role] = forms
    return transducer(layout.alphabet, root=root, leaves=leaves, rules=rules)


def each(layout, gate, *, on):
    """Apply a one-qubit gate independently to every occurrence of the selected roles."""
    selected = {on} if isinstance(on, str) else set(on)
    if not selected <= set(layout.alphabet):
        raise ValueError('gate selects an unknown wire role')
    matrix = gate(0)
    if matrix.controls:
        raise ValueError('each expects a single-qubit gate')

    def branch(memory, role, output):
        row = (matrix.matrix if role in selected else IDENTITY)[output]
        return [(bit, None, weight) for bit, weight in enumerate(row) if weight]

    return scan(layout, None, branch)


def fanout(layout, gate, *, control, targets):
    """Apply one controlled single-qubit gate to every selected target role."""
    selected = {targets} if isinstance(targets, str) else set(targets)
    if control not in layout.alphabet or not selected <= set(layout.alphabet) or control in selected:
        raise ValueError('fanout requires known and distinct control and target roles')
    operation = gate(0)
    if operation.controls:
        raise ValueError('fanout expects a single-qubit gate')

    # A layout can put the unique control before, after, or between targets.
    queue = [(0, 0)]
    seen = set(queue)
    for position, count in queue:
        if position in layout.accepting and count != 1:
            raise ValueError('each accepted fanout layout must have exactly one control wire')
        for role, successor in layout.edges[position].items():
            state = successor, min(2, count + (role == control))
            if state not in seen:
                seen.add(state)
                queue.append(state)

    def branch(memory, role, output):
        if role == control:
            if memory is None:
                yield output, output, 1
            else:
                yield output, memory, int(output == memory)
        elif role in selected and memory != 0:
            if memory is None:
                # A target above the control splits the linear form into
                # the two control-bit cases. The control wire masks one out.
                yield output, 0, 1
            for source, weight in enumerate(operation.matrix[output]):
                if weight:
                    yield source, 1, weight
        else:
            yield output, memory, 1

    return scan(layout, None, branch)


def parity_x(layout, *, controls, target, every=1):
    """Apply X at target with the parity of control occurrences 0, every, 2*every, …"""
    if not isinstance(every, int) or every < 1 or controls == target:
        raise ValueError('parity_x requires a positive stride and distinct roles')
    if {controls, target} - set(layout.alphabet):
        raise ValueError('parity_x selects an unknown wire role')

    def branch(memory, role, bit):
        position, parity = memory
        if role == controls:
            return [(bit, ((position + 1) % every, parity ^ (bit if position == 0 else 0)), 1)]
        if role == target:
            return [(bit ^ parity, (0, 0), 1)]
        return [(bit, memory, 1)]

    return scan(layout, (0, 0), branch)


def phase_if_all(layout, *, roles):
    """Apply -1 iff all occurrences of the selected roles have bit 1."""
    selected = set(roles)
    if not selected <= set(layout.alphabet):
        raise ValueError('phase predicate selects an unknown wire role')

    # Apply the sign on the final wire, where the predicate is fully known.
    if 0 in layout.accepting or any(layout.edges[q] for q in layout.accepting):
        raise ValueError('phase_if_all requires a layout with an explicit final wire')
    root = (0, True)
    queue, seen, leaves, rules = [root], {root}, [], {}
    for state in queue:
        pos, active = state
        if pos in layout.accepting:
            leaves.append(state)
        for role, next_pos in layout.edges[pos].items():
            forms = [[], [], [], []]
            for bit in (0, 1):
                match = active and (role not in selected or bit == 1)
                target = (next_pos, match)
                if target not in seen:
                    seen.add(target)
                    queue.append(target)
                forms[3 * bit].append(term(target, -1 if match and next_pos in layout.accepting else 1))
            rules[state, role] = forms
    return transducer(layout.alphabet, root=root, leaves=leaves, rules=rules)


def box(*qubits):
    """Declare a fixed-width gate block with local wire numbers in declaration order."""
    def decorate(function):
        @wraps(function)
        def build(*args, **kwargs):
            return Box(len(qubits), tuple(function(*range(len(qubits)), *args, **kwargs)))
        return build
    return decorate


@dataclass(frozen=True)
class Box:
    width: int
    gates: tuple

    def matrix(self):
        if not 1 <= self.width <= 8:
            raise ValueError('the dense box compiler supports widths 1 through 8')
        dimension = 1 << self.width
        rows = [[ONE if row == column else ZERO for column in range(dimension)]
                for row in range(dimension)]
        for gate in self.gates:
            if any(q not in range(self.width) for q in (gate.target, *gate.controls)):
                raise ValueError('gate references an out-of-range wire')
            if len(set((gate.target, *gate.controls))) != len(gate.controls) + 1:
                raise ValueError('gate controls and target must be distinct')
            mask = 1 << (self.width - gate.target - 1)
            controls = sum(1 << (self.width - control - 1) for control in gate.controls)
            updated = []
            for row in range(dimension):
                if row & controls != controls:
                    updated.append(rows[row])
                    continue
                matrix_row = gate.matrix[int(bool(row & mask))]
                updated.append([matrix_row[0] * a + matrix_row[1] * b
                                for a, b in zip(rows[row & ~mask], rows[row | mask])])
            rows = updated
        return tuple(tuple(row) for row in rows)

    def on(self, roles, *, alphabet=None):
        """Compile a box by taking residual blocks of its operator matrix."""
        roles = tuple(roles)
        if len(roles) != self.width:
            raise ValueError(f'box expects {self.width} roles, got {len(roles)}')
        alphabet = tuple(dict.fromkeys(roles)) if alphabet is None else tuple(alphabet)
        root = (0, self.matrix())
        leaf = ('leaf',)
        queue, seen, rules = [root], {root}, {}
        for depth, matrix in queue:
            half = len(matrix) // 2
            forms = [[], [], [], []]
            for output in (0, 1):
                for source in (0, 1):
                    residual = tuple(row[source * half:(source + 1) * half]
                                     for row in matrix[output * half:(output + 1) * half])
                    if half == 1:
                        if residual[0][0]:
                            forms[2 * output + source].append(term(leaf, residual[0][0]))
                    elif any(map(any, residual)):
                        target = (depth + 1, residual)
                        if target not in seen:
                            seen.add(target)
                            queue.append(target)
                        forms[2 * output + source].append(term(target))
            missing = {3 * bit for bit in (0, 1)
                       if not (forms[2 * bit] or forms[2 * bit + 1])
                       or not (forms[bit] or forms[bit + 2])}
            if missing:
                target = leaf
                if half > 1:
                    identity = tuple(tuple(ONE if row == col else ZERO for col in range(half))
                                     for row in range(half))
                    target = (depth + 1, identity)
                    if target not in seen:
                        seen.add(target)
                        queue.append(target)
                for side in missing:
                    forms[side].append(term(target, 0))
            rules[(depth, matrix), roles[depth]] = forms
        return transducer(alphabet, root=root, leaves=[leaf], rules=rules, _layered=True)


def then(*operators):
    if not operators:
        raise ValueError('then needs at least one operator')
    result = operators[0]
    for operator in operators[1:]:
        if result.alphabet != operator.alphabet:
            raise ValueError('then requires identical wire alphabets')
        result = Operator(result.alphabet, 'then', (), (result, operator))
    return result


def append(first, suffix):
    """Sequence along wires. The first operator must end at terminal-only leaf states."""
    if first.alphabet != suffix.alphabet:
        raise ValueError('append requires identical wire alphabets')
    return Operator(first.alphabet, 'append', (), (first, suffix))


def sweep(block, *, step, stop, role, backwards=False):
    """Repeat a box over overlapping windows, using the explicit stop wire role."""
    if not 1 <= step < block.width <= 2 * step or role == stop:
        raise ValueError('sweep needs 1 or 2 overlapping boxes and distinct role/stop labels')
    op = block.on((role,) * block.width)
    return Operator((role, stop), 'sweep', (step, 1, int(backwards), _vector([0] * block.width)), (op,))


def basis_family(layout, *, fixed=None):
    """One color word per basis ket. Fixed roles use color 0; free roles use 0 or 1."""
    fixed = {} if fixed is None else fixed
    if set(fixed) - set(layout.alphabet) or any(bit not in (0, 1) for bit in fixed.values()):
        raise ValueError('fixed basis wires must name roles and bit values')
    rows = []
    for state, mapping in enumerate(layout.edges):
        for role, successor in mapping.items():
            chosen = [(0, fixed[role])] if role in fixed else [(0, 0), (1, 1)]
            for color, bit in chosen:
                rows.append([state, layout.alphabet.index(role), color,
                             [[successor, [1 - bit, 0, 0, 0, 0]]],
                             [[successor, [bit, 0, 0, 0, 0]]]])
    return dict(states=len(layout.edges), symbols=len(layout.alphabet), colors=2, root=0,
                leaves=sorted(layout.accepting), rules=rows)


class Session:
    """Evaluate whole SWTA transformations and collect exact verification results."""

    def __init__(self, *, optimize=True):
        self.optimize = optimize
        self.instructions = []
        self._operators = {}
        self._automata = []

    def _line(self, *parts):
        self.instructions.append(_tokens(parts))

    def _operator(self, op):
        if id(op) not in self._operators:
            children = [self._operator(child) for child in op.inputs]
            index = len(self._operators)
            self._operators[id(op)] = (op, index)
            self._line(op.command, children, op.data)
        return self._operators[id(op)][1]

    def _allocate(self, alphabet):
        index = len(self._automata)
        self._automata.append(_alphabet(alphabet))
        return index

    def load(self, automaton, alphabet):
        alphabet = _alphabet(alphabet)
        if automaton['symbols'] != len(alphabet):
            raise ValueError('SWTA symbol count does not match the supplied roles')
        states, colors = automaton['states'], automaton['colors']
        root, leaves = automaton['root'], automaton['leaves']
        if states < 1 or colors < 1 or root not in range(states) or any(q not in range(states) for q in leaves):
            raise ValueError('invalid SWTA states, root, leaf set or color count')
        rows, seen = [], set()
        for q, s, c, left, right in automaton['rules']:
            if (q, s, c) in seen or q not in range(states) or s not in range(len(alphabet)) or c not in range(colors):
                raise ValueError('duplicate or invalid SWTA transition')
            seen.add((q, s, c))
            if not left or not right:
                raise ValueError('a defined SWTA rule needs both branches')
            for form in (left, right):
                if len({target for target, _ in form}) != len(form):
                    raise ValueError('combine repeated SWTA terms before loading')
                for target, values in form:
                    if target not in range(states) or len(values) != 5 or not all(isinstance(v, int) for v in values) or values[4] < 0:
                        raise ValueError('invalid SWTA successor or coefficient')
            rows.append((q, s, c, _vector((target, *coef) for target, coef in left),
                         _vector((target, *coef) for target, coef in right)))
        self._line('swta', states, len(alphabet), colors, root, _vector(leaves), _vector(rows))
        return self._allocate(alphabet)

    def reference_swta(self, enum_value, alphabet):
        self._line('preset_swta', enum_value)
        return self._allocate(alphabet)

    def lift(self, swta, alphabet):
        """Copy the rules for a one-symbol SWTA to all roles in a new alphabet."""
        self._line('lift', swta, len(alphabet))
        return self._allocate(alphabet)

    def apply(self, swta, *operators):
        """Apply each operator to every tree in the current SWTA, returning a new handle."""
        alphabet = self._automata[swta]
        for operator in operators:
            if alphabet != operator.alphabet:
                raise ValueError(f'expected wire roles {alphabet}, got {operator.alphabet}')
            self._line('apply', swta, self._operator(operator), int(self.optimize))
            swta = self._allocate(alphabet)
        return swta

    def equivalent(self, first, second):
        if self._automata[first] != self._automata[second]:
            raise ValueError('functional equivalence requires the same wire roles')
        self._line('equiv', first, second)

    def same_domain(self, first, second):
        if self._automata[first] != self._automata[second]:
            raise ValueError('domain equivalence requires the same wire roles')
        self._line('same_domain', first, second)

    def size(self, swta):
        self._line('size', swta)

    def dump(self, swta):
        self._line('dump', swta)

    def run(self):
        runner = Path(__file__).resolve().parent / '.autoq' / 'qflow'
        if not runner.exists():
            raise RuntimeError('build the runner first with python3 setup.py')
        execution = subprocess.run([str(runner)], input='\n'.join(self.instructions) + '\n',
                                   text=True, capture_output=True)
        if execution.returncode:
            raise RuntimeError(execution.stderr.strip() or f'AutoQ-Para runner exited {execution.returncode}')
        return [json.loads(line) for line in execution.stdout.splitlines()]
