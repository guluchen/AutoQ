import itertools
from fractions import Fraction
import random
import unittest

from swta_inclusion import Automaton, check, parse_coefficient


A = ("a", 1)
B = ("a", 2)
C = ("b", 1)


class FunctionalInclusionTest(unittest.TestCase):
    def test_cyclic_weighted_sums(self):
        mixed = ((0, Fraction(1, 2)), (1, Fraction(1, 2)))
        from_zero = ((0, 1),)
        from_one = ((1, 1),)
        unit = Automaton(0, frozenset({0}), ({A: (from_zero, from_zero)},))
        cycle = Automaton(0, frozenset({0, 1}), (
            {A: (mixed, from_one)},
            {A: (from_zero, mixed)},
        ))
        result = check(cycle, unit, equivalence=True)
        self.assertTrue(result.holds)
        self.assertEqual(result.strategy, "worklist")
        self.assertGreater(result.maximum_rank, 1)

        # The empty word and every one-level tree agree. Two right branches
        # expose the amplitude change in the second state.
        different = Automaton(0, cycle.leaves, (
            cycle.transitions[0],
            {A: (from_zero, ((1, -1),))},
        ))
        result = check(cycle, different, equivalence=True)
        self.assertEqual(result.mismatch, "amplitude")

    def test_zero_coefficient_retains_its_domain_obligation(self):
        guarded = ((1, 1), (2, 0))
        leaf = ((1, 1),)
        restricted = Automaton(0, frozenset({1}), ({A: (guarded, leaf)}, {}, {}))
        unrestricted = Automaton(0, frozenset({1}), ({A: (leaf, leaf)}, {}))
        self.assertTrue(check(restricted, unrestricted).holds)
        self.assertEqual(check(unrestricted, restricted).mismatch, "domain")
        self.assertEqual(check(restricted, unrestricted, equivalence=True).mismatch, "domain")

    def test_cancellation_and_complex_coefficients(self):
        z = parse_coefficient([0, 1, 0, 0])
        self.assertEqual(z * z * z * z, -1)
        sqrt_half = parse_coefficient([0, "1/2", 0, "-1/2"])
        self.assertEqual(sqrt_half * sqrt_half, Fraction(1, 2))
        zero = ((1, 0),)
        cancelling = ((1, z), (2, -z))
        left = Automaton(0, frozenset({1, 2}), ({A: (cancelling, zero)}, {}, {}))
        right = Automaton(0, frozenset({1}), ({A: (zero, zero)}, {}))
        result = check(left, right, equivalence=True)
        self.assertTrue(result.holds)
        self.assertEqual(result.strategy, "topological")

    def test_zero_weight_edge_can_make_a_productive_cycle(self):
        zero = ((0, 0),)
        cycle = Automaton(0, frozenset({0}), ({A: (zero, zero)},))
        result = check(cycle, cycle)
        self.assertTrue(result.holds)
        self.assertEqual(result.strategy, "worklist")

    def test_variable_depth_dag_uses_topological_inclusion(self):
        leaf = ((1, 1),)
        mid = ((2, 1),)
        dag = Automaton(0, frozenset({1}), ({A: (leaf, leaf), B: (mid, mid)}, {}, {A: (leaf, leaf)}))
        result = check(dag, dag)
        self.assertTrue(result.holds)
        self.assertEqual(result.strategy, "topological")

    def test_bounded_check_agrees_with_general_check_on_layered_inputs(self):
        first = ((1, 1),)
        second = ((2, 1),)
        terminal = ((3, 1),)
        left = Automaton(0, frozenset({3}), ({A: (first, second)},
                         {A: (terminal, terminal)}, {A: (terminal, terminal)}, {}))
        # Sharing the same successor between two branches is legal.
        merged = Automaton(0, left.leaves, ({A: (first, first)},
                           {A: (terminal, terminal)}, {}, {}))
        zero = ((3, 0),)
        changed = Automaton(0, left.leaves, (left.transitions[0],
                            {A: (zero, terminal)}, left.transitions[2], {}))
        for right, expected in ((merged, True), (changed, False)):
            result = check(left, right, equivalence=True)
            slower = check(left, right, equivalence=True, use_bounded=False)
            self.assertEqual(result.strategy, "bounded")
            self.assertEqual(slower.strategy, "topological")
            self.assertEqual(result.holds, expected)
            self.assertEqual(result.holds, slower.holds)

    def test_matches_explicit_trees_on_random_acyclic_automata(self):
        random_source = random.Random(29)
        labels = (A, B, C)
        words = [w for size in range(4) for w in itertools.product(labels, repeat=size)]

        def random_automaton():
            transitions = [{} for _ in range(4)]
            for source in range(3):
                for label in labels:
                    if random_source.randrange(3) != 0:
                        forms = []
                        for _ in (0, 1):
                            pool = list(range(source + 1, 4))
                            children = random_source.sample(pool, random_source.randint(1, len(pool)))
                            forms.append(tuple((state, random_source.choice((-1, 0, 1)))
                                               for state in children))
                        transitions[source][label] = tuple(forms)
            return Automaton(0, frozenset(s for s in range(4) if random_source.getrandbits(1)),
                             tuple(transitions))

        def evaluate(automaton, state, word):
            if not word:
                return (1,) if state in automaton.leaves else None
            forms = automaton.transitions[state].get(word[0])
            if forms is None:
                return None
            output = []
            for branch in forms:
                subtree = [0] * (1 << (len(word) - 1))
                for target, weight in branch:
                    tree = evaluate(automaton, target, word[1:])
                    if tree is None:
                        return None
                    subtree = [x + weight * y for x, y in zip(subtree, tree)]
                output.extend(subtree)
            return tuple(output)

        for _ in range(50):
            a, b = random_automaton(), random_automaton()
            observations = [(evaluate(a, a.root, w), evaluate(b, b.root, w)) for w in words]
            self.assertEqual(check(a, b).holds, all(x is None or x == y for x, y in observations))
            self.assertEqual(check(a, b, equivalence=True).holds, all(x == y for x, y in observations))


if __name__ == "__main__":
    unittest.main()
