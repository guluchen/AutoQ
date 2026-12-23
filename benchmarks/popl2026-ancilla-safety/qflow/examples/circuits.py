"""Circuit definitions for §4 of Parameterized Verification of Quantum Circuits."""
from qflow import (CCX, CX, H, Rz, S, Sdg, X, Gate, ONE, ZERO, append, box, each, fanout,
                   parity_x, phase, scan, sqrtX, sweep, wires)

BV_ROLES = ('work', 'ancilla')
GROVER_ROLES = ('work', 'scratch', 'last_work')
CHAIN_ROLES = ('wire', 'stop')


def ghz(*, staircase=False):
    layout = wires(('control', 'target'), prefix=('control',), cycle=('target',))
    prepare = each(layout, H, on='control')
    if not staircase:
        return layout, (prepare, fanout(layout, X, control='control', targets='target'))

    def propagate(previous_output, role, output):
        source = output if role == 'control' else output ^ previous_output
        return [(source, output, 1)]

    return layout, (prepare, scan(layout, 0, propagate))


def bernstein_vazirani():
    layout = wires(BV_ROLES, cycle=('work',), suffix=('ancilla',))
    hadamards = each(layout, H, on=BV_ROLES)
    oracle = parity_x(layout, controls='work', target='ancilla', every=2)
    return hadamards, oracle, hadamards


def bv_arbitrary_secret():
    layout = wires(('secret', 'work', 'ancilla'), cycle=('secret', 'work'), suffix=('ancilla',))

    def oracle(memory, role, bit):
        secret, parity = memory
        if role == 'secret':
            return [(bit, (bit, parity), 1)]
        if role == 'work':
            return [(bit, (0, parity ^ (secret & bit)), 1)]
        return [(bit ^ parity, (0, 0), 1)]

    hadamards = each(layout, H, on=('work', 'ancilla'))
    return layout, (hadamards, scan(layout, (0, 0), oracle), hadamards)


def grover_layout():
    return wires(GROVER_ROLES, prefix=('work',), cycle=('work', 'scratch'),
                 suffix=('last_work', 'scratch'))


def controlled_phase(layout, *, on_last_scratch=False, via_ccx=False):
    def branch(memory, role, bit):
        carry, past_last_work = memory
        sign = 1
        if role == 'work':
            carry &= bit
        elif role == 'last_work':
            carry &= bit
            past_last_work = True
            if not on_last_scratch:
                sign = -1 if carry else 1
                carry = 0
        elif past_last_work:
            if on_last_scratch and carry and bit:
                sign = -1
            carry = 0
        elif via_ccx:
            # A CCX into scratch computes this bit. The reverse CCX cascade
            # restores every scratch bit, so only the phase remains visible.
            carry ^= bit
        return [(bit, (carry, past_last_work), sign)]

    return scan(layout, (1, False), branch)


def grover(*, via_ccx=False, artifact_oracle=False):
    layout = grover_layout()
    work = ('work', 'last_work')
    flip = each(layout, X, on=work)
    hadamards = each(layout, H, on=work)
    oracle = controlled_phase(layout, on_last_scratch=artifact_oracle, via_ccx=via_ccx)
    diffuser = controlled_phase(layout, via_ccx=via_ccx)
    return flip, oracle, flip, hadamards, flip, diffuser, flip, hadamards


@box('carry', 'b', 'a')
def majority(carry, b, a):
    return CX(a, b), CX(a, carry), CCX(carry, b, a)


@box('carry', 'b', 'a')
def unmajority_add(carry, b, a):
    return CCX(carry, b, a), CX(a, carry), CX(carry, b)


def ripple_carry():
    end_layout = wires(CHAIN_ROLES, cycle=('wire',), suffix=('stop', 'wire', 'wire'))

    def copy_carry(stage, role, bit):
        if role == 'stop':
            return [(bit, ('read_carry', 0), 1)]
        action, carry = stage
        if action == 'read_carry':
            return [(bit, ('write_carry', bit), 1)]
        if action == 'write_carry':
            return [(bit ^ carry, ('done', 0), 1)]
        return [(bit, stage, 1)]

    last_wire = each(wires(CHAIN_ROLES, prefix=('wire',)), lambda q: Rz(q, 0), on='wire')
    compute = sweep(majority(), step=2, role='wire', stop='stop')
    uncompute = sweep(unmajority_add(), step=2, role='wire', stop='stop', backwards=True)
    return (append(compute, last_wire), scan(end_layout, ('wait', 0), copy_carry),
            append(uncompute, last_wire))


@box('left_data', 'unused', 'right_data', 'syndrome')
def syndrome_box(left_data, unused, right_data, syndrome):
    return CX(left_data, syndrome), CX(right_data, syndrome)


def syndrome_extraction():
    return sweep(syndrome_box(), step=2, role='wire', stop='stop')


@box('left', 'right')
def zz_box(left, right, *, artifact=True):
    rotation = Gate(((phase(-1), ZERO), (ZERO, ONE)), right) if artifact else Rz(right, half_angle=1)
    return CX(left, right), rotation, CX(left, right)


@box('left', 'right')
def xx_box(left, right, *, artifact=True):
    return H(left), H(right), *zz_box(artifact=artifact).gates, H(left), H(right)


@box('left', 'right')
def yy_box(left, right, *, artifact=True):
    # The published artifact applies S on both sides. Sdg at the input
    # implements the literal conjugation for exp(-i*pi*YY/4).
    first = S if artifact else Sdg
    return first(left), first(right), *xx_box(artifact=artifact).gates, S(left), S(right)


@box('left', 'right')
def zz_x_box(left, right):
    return *zz_box().gates, X(right)


def heisenberg_round(*, optimized=False, artifact=True):
    layout = wires(CHAIN_ROLES, cycle=('wire',), suffix=('stop', 'wire'))

    def pair_sweep(block):
        return sweep(block, step=1, role='wire', stop='stop')

    zz = pair_sweep(zz_box(artifact=artifact))
    if not optimized:
        return pair_sweep(xx_box(artifact=artifact)), pair_sweep(yy_box(artifact=artifact)), zz

    def flip_last(previous_stop, role, bit):
        return [(bit ^ previous_stop, role == 'stop', 1)]

    hadamards = each(layout, H, on=CHAIN_ROLES)
    s = each(layout, S, on=CHAIN_ROLES)
    if not artifact:
        middle = each(layout, lambda q: sqrtX(q, inverse=True), on=CHAIN_ROLES)
        return hadamards, zz, middle, zz, hadamards, s, zz
    return (hadamards, zz, each(layout, sqrtX, on=CHAIN_ROLES), pair_sweep(zz_x_box()),
            scan(layout, False, flip_last), hadamards, s, zz)
