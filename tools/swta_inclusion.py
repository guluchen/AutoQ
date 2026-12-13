"""Exact functional inclusion for synchronized weighted tree automata."""

import argparse
from collections import deque
from dataclasses import asdict, dataclass
from fractions import Fraction
import json
from pathlib import Path
from time import perf_counter_ns
from typing import Optional, Union


@dataclass(frozen=True)
class Cyclotomic:
    """Coefficients in the basis 1, z, z², z³, where z = exp(iπ/4)."""

    terms: tuple

    def __bool__(self):
        return any(self.terms)

    def __add__(self, other):
        return coefficient(a + b for a, b in zip(self.terms, terms(other)))

    __radd__ = __add__

    def __neg__(self):
        return coefficient(-a for a in self.terms)

    def __mul__(self, other):
        if not isinstance(other, Cyclotomic):
            return coefficient(a * other for a in self.terms)
        result = [0, 0, 0, 0]
        for i, a in enumerate(self.terms):
            for j, b in enumerate(other.terms):
                power = i + j
                result[power % 4] += a * b if power < 4 else -a * b
        return coefficient(result)

    __rmul__ = __mul__


Coefficient = Union[Fraction, Cyclotomic]
Label = tuple[str, int]
Form = tuple[tuple[int, Coefficient], ...]
Vector = dict[int, Coefficient]
Frontier = frozenset[int]


def terms(value):
    return value.terms if isinstance(value, Cyclotomic) else (value, 0, 0, 0)


def coefficient(values):
    values = tuple(values)
    if len(values) != 4:
        raise ValueError("a cyclotomic coefficient has four components")
    return Cyclotomic(values) if any(values[1:]) else values[0]


def parse_coefficient(value):
    def rational(x):
        if type(x) not in (int, str):
            raise ValueError("use integers or exact rational strings as coefficients")
        return Fraction(x)

    if isinstance(value, list):
        return coefficient(rational(x) for x in value)
    return rational(value)


@dataclass(frozen=True)
class Automaton:
    root: int
    leaves: frozenset[int]
    transitions: tuple[dict[Label, tuple[Form, Form]], ...]


def load_json(path: Path) -> Automaton:
    data = json.loads(path.read_text())
    count = data["states"]
    if type(count) != int or count < 1:
        raise ValueError("states must be a positive integer")
    rules = [{} for _ in range(count)]

    def state(index):
        if type(index) != int or not 0 <= index < count:
            raise ValueError(f"invalid state index {index!r}")
        return index

    def form(entries):
        parts = tuple((state(target), parse_coefficient(value)) for target, value in entries)
        if not parts or len({target for target, _ in parts}) != len(parts):
            raise ValueError("a branch must list one coefficient per supported successor")
        return parts

    for rule in data["transitions"]:
        label = (rule["symbol"], rule["color"])
        if type(label[0]) != str or type(label[1]) != int or label[1] < 0:
            raise ValueError("a label needs a string symbol and a non-negative integer color")
        by_label = rules[state(rule["state"])]
        if label in by_label:
            raise ValueError(f"duplicate transition for {label!r}")
        by_label[label] = (form(rule["left"]), form(rule["right"]))
    return Automaton(state(data["root"]), frozenset(map(state, data["leaves"])), tuple(rules))


def load_paper_export(path: Path) -> Automaton:
    """Read the sparse, one-symbol interchange used for the AutoQ-Para comparison."""
    with path.open() as stream:
        count, colors, rows = map(int, stream.readline().split())
        if count < 2 or colors < 1 or rows < 0:
            raise ValueError("invalid sparse SWTA header")
        rules = [{} for _ in range(count)]
        weights = {}

        def edge(data):
            target, *value = data
            if not 0 <= target < count:
                raise ValueError("sparse SWTA edge targets an invalid state")
            key = tuple(value)
            if key not in weights:
                *components, power = value
                scale = Fraction(2) ** (-(power // 2))
                weight = coefficient(c * scale for c in components)
                if power % 2:
                    weight *= coefficient((0, Fraction(1, 2), 0, Fraction(-1, 2)))
                weights[key] = weight
            return ((target, weights[key]),)

        for _ in range(rows):
            row = list(map(int, stream.readline().split()))
            if len(row) != 14:
                raise ValueError("invalid sparse SWTA transition")
            state, color = row[:2]
            label = ("q", color)
            if not 0 <= state < count or not 0 <= color < colors or label in rules[state]:
                raise ValueError("invalid or duplicate sparse SWTA transition")
            rules[state][label] = (edge(row[2:8]), edge(row[8:]))
        if stream.read().strip():
            raise ValueError("unexpected data after the sparse SWTA transitions")
    return Automaton(1, frozenset({0}), tuple(rules))


def frontier_edges(automaton, frontier, memo):
    if not frontier:
        return {}
    if frontier not in memo:
        transitions = automaton.transitions
        labels = set.intersection(*(set(transitions[state]) for state in frontier))
        # Formal support includes every listed state, even for a zero coefficient.
        memo[frontier] = {
            label: frozenset(target for state in frontier
                             for branch in transitions[state][label] for target, _ in branch)
            for label in labels
        }
    return memo[frontier]


def domain_product(left, right, equivalence):
    """Return the reachable paired structural frontiers and their final locations."""
    root = (frozenset({left.root}), frozenset({right.root}))
    locations = [root]
    ids = {root: 0}
    edges = []
    accepting = set()
    left_cache, right_cache = {}, {}
    for a, b in locations:
        a_final = bool(a) and a <= left.leaves
        b_final = bool(b) and b <= right.leaves
        if (a_final and not b_final) or (equivalence and b_final and not a_final):
            return None
        if a_final:
            accepting.add(len(edges))
        a_edges = frontier_edges(left, a, left_cache)
        b_edges = frontier_edges(right, b, right_cache)
        labels = a_edges.keys() | b_edges.keys() if equivalence else a_edges
        outgoing = []
        for label in sorted(labels):
            target = (a_edges.get(label, frozenset()), b_edges.get(label, frozenset()))
            if target not in ids:
                ids[target] = len(locations)
                locations.append(target)
            outgoing.append((label, ids[target]))
        edges.append(outgoing)
    return edges, accepting


def accepting_predecessors(edges, accepting):
    incoming = [[] for _ in edges]
    for source, outgoing in enumerate(edges):
        for _, target in outgoing:
            incoming[target].append(source)
    useful = set(accepting)
    work = list(accepting)
    for target in work:
        for source in incoming[target]:
            if source not in useful:
                useful.add(source)
                work.append(source)
    return useful


def topological_order(edges, useful):
    incoming = dict.fromkeys(useful, 0)
    for source in useful:
        for _, target in edges[source]:
            if target in useful:
                incoming[target] += 1
    order = [state for state, degree in incoming.items() if degree == 0]
    for source in order:
        for _, target in edges[source]:
            if target in useful:
                incoming[target] -= 1
                if incoming[target] == 0:
                    order.append(target)
    return order if len(order) == len(useful) else None


def fixed_depth_single_successor(automaton):
    depths = {automaton.root: 0}
    order = [automaton.root]
    leaf_depths = set()
    for source in order:
        depth = depths[source]
        if source in automaton.leaves:
            leaf_depths.add(depth)
        for branches in automaton.transitions[source].values():
            for form in branches:
                if len(form) != 1:
                    return False
                target, _ = form[0]
                if target in depths:
                    if depths[target] != depth + 1:
                        return False
                else:
                    depths[target] = depth + 1
                    order.append(target)
    return len(leaf_depths) == 1


def scale(value, factor):
    if not value or not factor:
        return 0
    return value if factor == 1 else value * factor


def bounded_invariant(left, right, edges, accepting, order, useful):
    """The exact bounded Karr check with at most two coefficients per state pair."""
    bases = [{} for _ in edges]
    bases[0][(left.root, right.root)] = [(1, 1)]
    rank, rows = 1, 1
    for location in order:
        for (a, b), basis in bases[location].items():
            if location in accepting and any(x + -y for x, y in basis):
                return False, rows, rank
            for label, target in edges[location]:
                if target not in useful:
                    continue
                branches = zip(left.transitions[a][label], right.transitions[b][label])
                for ((dest_a, wa),), ((dest_b, wb),) in branches:
                    pair = (dest_a, dest_b)
                    new = bases[target].get(pair)
                    for x, y in basis:
                        if new and len(new) == 2:
                            break
                        u, v = scale(x, wa), scale(y, wb)
                        if not u and not v:
                            continue
                        if not new:
                            new = [(u, v)]
                            bases[target][pair] = new
                            rows += 1
                        else:
                            p, q = new[0]
                            if (q or v) and p * v + -(q * u):
                                new[:] = [(1, 0), (0, 1)]
                                rows += 1
                                rank = 2
    return True, rows, rank


def accumulate(row, index, value):
    total = row.get(index, 0) + value
    if total:
        row[index] = total
    else:
        row.pop(index, None)


def add_independent(row: Vector, basis: dict[int, Vector]) -> Optional[Vector]:
    """Insert a sparse echelon row using fraction-free elimination over the field."""
    while row:
        pivot = min(row)
        previous = basis.get(pivot)
        if previous is None:
            basis[pivot] = row
            return row
        scale, factor = previous[pivot], row[pivot]
        row = {index: scale * value for index, value in row.items()}
        for index, value in previous.items():
            accumulate(row, index, -factor * value)
    return None


def zero_invariant(left, right, edges, accepting, useful, order):
    offset = len(left.transitions)
    bases = [{} for _ in edges]
    initial = {left.root: Fraction(1), offset + right.root: Fraction(-1)}
    add_independent(initial, bases[0])
    queue = deque([(0, initial)])

    def pending_rows():
        if order is None:
            while queue:
                yield queue.popleft()
        else:
            for location in order:
                for row in bases[location].values():
                    yield location, row

    largest_rank, independent_rows = 1, 1
    for location, row in pending_rows():
        # At a final frontier, every active state has the leaf value one.
        if location in accepting and sum(row.values()):
            return False, independent_rows, largest_rank
        for label, target in edges[location]:
            if target not in useful:
                continue
            for branch in (0, 1):
                successor = {}
                for state, value in row.items():
                    if state < offset:
                        form = left.transitions[state][label][branch]
                        shift = 0
                    else:
                        form = right.transitions[state - offset][label][branch]
                        shift = offset
                    for dest, weight in form:
                        if weight:
                            accumulate(successor, dest + shift, value * weight)
                added = add_independent(successor, bases[target])
                if added is not None:
                    independent_rows += 1
                    largest_rank = max(largest_rank, len(bases[target]))
                    if order is None:
                        queue.append((target, added))
    return True, independent_rows, largest_rank


@dataclass(frozen=True)
class Result:
    holds: bool
    mismatch: Optional[str]
    strategy: str
    domain_states: Optional[int]
    basis_rows: int
    maximum_rank: int
    domain_ns: int
    invariant_ns: int


def check(left: Automaton, right: Automaton, *, equivalence: bool = False,
          use_bounded: bool = True) -> Result:
    """Check functional inclusion, or equivalence, over all finite words."""
    start = perf_counter_ns()
    domain = domain_product(left, right, equivalence)
    after_domain = perf_counter_ns()
    if domain is None:
        return Result(False, "domain", "domain", None, 0, 0, after_domain - start, 0)
    edges, accepting = domain
    useful = accepting_predecessors(edges, accepting)
    order = topological_order(edges, useful)
    if not useful:
        strategy = "empty"
        holds, rows, rank = True, 0, 0
    elif (order is not None and use_bounded and fixed_depth_single_successor(left)
          and fixed_depth_single_successor(right)):
        strategy = "bounded"
        holds, rows, rank = bounded_invariant(left, right, edges, accepting, order, useful)
    else:
        strategy = "worklist" if order is None else "topological"
        holds, rows, rank = zero_invariant(left, right, edges, accepting, useful, order)
    return Result(holds, None if holds else "amplitude", strategy, len(edges), rows, rank,
                  after_domain - start, perf_counter_ns() - after_domain)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--equivalence", action="store_true")
    parser.add_argument("--paper-export", action="store_true")
    parser.add_argument("--general", action="store_true", help="Use the general sparse invariant checker.")
    args = parser.parse_args()
    load = load_paper_export if args.paper_export else load_json
    try:
        result = check(load(args.left), load(args.right), equivalence=args.equivalence,
                       use_bounded=not args.general)
    except (KeyError, OSError, TypeError, ValueError, ZeroDivisionError) as error:
        parser.error(str(error))
    print(json.dumps(asdict(result)))
    return 0 if result.holds else 1


if __name__ == "__main__":
    raise SystemExit(main())
