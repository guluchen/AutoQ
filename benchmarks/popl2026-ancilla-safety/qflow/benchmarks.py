"""Reproduce the five POPL Table 1 experiments and compare SWTA sizes."""
import argparse
import json
from pathlib import Path

from examples.circuits import (BV_ROLES, CHAIN_ROLES, GROVER_ROLES, bernstein_vazirani,
                               grover, grover_layout, heisenberg_round, ripple_carry, syndrome_extraction)
from qflow import Operator, Session, append, scan, then, wires


def reference(number, alphabet):
    return Operator(alphabet, 'preset_wtt', (number, len(alphabet)))


def reference_sweep(box, width, step, *, backwards=False):
    return Operator(CHAIN_ROLES, 'sweep', (step, 1, int(backwards), (width, *([0] * width))), (box,))


def variants(case, *, staged=False):
    wire = ('wire',)
    if case == 'BV':
        h, parity = (reference(i, BV_ROLES) for i in (0, 1))
        return BV_ROLES, 0, 1, [('circuit', (h, parity, h), bernstein_vazirani())]
    if case == 'Grover':
        flip, h = (reference(i, GROVER_ROLES) for i in (10, 11))
        implementations = []
        for label, (oracle, diffusion) in [('direct', (8, 9)), ('CCX', (12, 13))]:
            ref = (flip, reference(oracle, GROVER_ROLES), flip, h,
                   flip, reference(diffusion, GROVER_ROLES), flip, h)
            implementations.append((label, ref, grover(via_ccx=label == 'CCX', artifact_oracle=True)))
        return GROVER_ROLES, 8, None, implementations
    if case == 'Adder':
        maj = reference_sweep(reference(30, wire), 3, 2)
        uma = reference_sweep(then(*(reference(i, wire) for i in (20, 21, 22))), 3, 2, backwards=True)
        tail = reference(100, CHAIN_ROLES)
        ref = then(append(maj, tail), reference(32, CHAIN_ROLES), append(uma, tail))
        stages = ripple_carry()
        return CHAIN_ROLES, 11, 12, [('circuit', (ref,), stages if staged else (then(*stages),))]
    if case == 'QECC':
        ref = reference_sweep(then(reference(40, wire), reference(41, wire)), 4, 2)
        return CHAIN_ROLES, 20, 21, [('circuit', (ref,), (syndrome_extraction(),))]
    if case == 'Hamiltonian':
        zz, xx, yy, zz_x = [reference_sweep(reference(i, wire), 2, 1) for i in (60, 61, 62, 63)]
        h, s, root_x, last_x = [reference(i, CHAIN_ROLES) for i in (64, 65, 66, 67)]
        return CHAIN_ROLES, 30, None, [
            ('three sweeps', (xx, yy, zz), heisenberg_round()),
            ('rewritten', (h, zz, root_x, zz_x, last_x, h, s, zz), heisenberg_round(optimized=True)),
        ]
    raise ValueError(case)


def trajectory(session, automaton, operators, *, optimize):
    session.optimize = optimize
    for operator in operators:
        automaton = session.apply(automaton, operator)
    return automaton


def peak_size(initial, steps):
    return [max(numbers) for numbers in zip(initial, *(step['product'] for step in steps))]


def benchmark(case, mode):
    alphabet, pre, post, programs = variants(case, staged=mode == 'staged')
    session = Session()
    input_swta = session.reference_swta(pre, alphabet)
    session.size(input_swta)
    results = []
    expected = session.reference_swta(post, alphabet if case != 'QECC' else ('wire',)) if post is not None else None
    fixture_needs_layout = case in ('Grover', 'QECC')
    if case == 'QECC':
        # Restore the artifact postcondition's unique staircase stop marker.
        layout = wires(alphabet, prefix=('wire',), cycle=('wire', 'wire'),
                       suffix=('stop', 'wire', 'wire'))
        guard = scan(layout, None, lambda memory, role, bit: [(bit, None, 1)])
        expected = session.apply(session.lift(expected, alphabet), guard)
    if case == 'Grover':
        guard = scan(grover_layout(), None, lambda memory, role, bit: [(bit, None, 1)])
    source = session.apply(input_swta, guard) if fixture_needs_layout else input_swta
    for label, reference_ops, qflow_ops in programs:
        baseline = trajectory(session, input_swta, reference_ops, optimize=False)
        output = trajectory(session, source, qflow_ops, optimize=mode != 'raw')
        session.equivalent(baseline, output)
        session.same_domain(source, output)
        if expected is not None:
            session.equivalent(output, expected)
        else:
            expected = output
        results.append((label, len(reference_ops), len(qflow_ops)))
    values = iter(session.run())
    initial = next(values)['size']
    if case == 'QECC':
        next(values)  # annotation of the expected state
    if fixture_needs_layout:
        guarded = next(values)
    result = []
    for label, old_steps, new_steps in results:
        baseline = [next(values) for _ in range(old_steps)]
        current = [next(values) for _ in range(new_steps)]
        if fixture_needs_layout:
            current.insert(0, guarded)
        reference_match = next(values)['equivalent']
        total = next(values)['equivalent']
        property_match = next(values)['equivalent'] if post is not None or result else None
        size_pass = all(current_size <= original_size for current_size, original_size in
                        zip(current[-1]['output'], baseline[-1]['output']))
        peak_pass = all(current_size <= original_size for current_size, original_size in
                        zip(peak_size(initial, current), peak_size(initial, baseline)))
        result.append(dict(case=case, variant=label, input=initial, baseline=baseline,
                           current=current, reference_match=reference_match, total=total,
                           property_match=property_match, size_pass=size_pass, peak_pass=peak_pass))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cases = ['BV', 'Grover', 'Adder', 'QECC', 'Hamiltonian']
    parser.add_argument('--case', choices=cases, action='append')
    parser.add_argument('--mode', choices=['raw', 'compact', 'staged'], default='staged')
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    rows = [row for case in args.case or cases for row in benchmark(case, args.mode)]
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + '\n')
    print('Case / variant | input | original final | QFlow final | original peak | QFlow peak | reference | property | total | size | peak')
    for row in rows:
        original_peak = peak_size(row['input'], row['baseline'])
        peak = peak_size(row['input'], row['current'])
        print(f"{row['case']} / {row['variant']} | {row['input']} | {row['baseline'][-1]['output']} | "
              f"{row['current'][-1]['output']} | {original_peak} | {peak} | {row['reference_match']} | "
              f"{row['property_match']} | {row['total']} | {row['size_pass']} | {row['peak_pass']}")
    if not all(row['reference_match'] and row['total'] and row['property_match'] is not False for row in rows):
        raise SystemExit(1)
    if args.mode != 'raw' and not all(row['size_pass'] for row in rows):
        raise SystemExit(1)
    if args.mode == 'staged' and not all(row['peak_pass'] for row in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
