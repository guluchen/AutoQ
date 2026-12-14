"""Check the exact dirty-MCX blocks in the selected CAV 2026 Grover circuits."""

from itertools import cycle
import json
from pathlib import Path
import re

from benchmark_runner import MANIFEST, SUITE


def mcx_block(controls, target):
    """Return the borrowed-bit ladder as it appears in these QASM files."""
    ladder = [("r[0]", "r[1]", "anc[0]")]
    ladder.extend((f"r[{i + 1}]", f"anc[{i - 1}]", f"anc[{i}]") for i in range(1, controls - 2))
    ladder.append((f"r[{controls - 1}]", f"anc[{controls - 3}]", target))
    # Each target flip reads the last borrowed bit. Its difference between
    # the two reads is the product of the preceding controls: the difference
    # begins at anc[0], then gets multiplied by the next control at each rung.
    # Reversing the middle borrowed-bit permutation restores every ancilla.
    return ladder[::-1] + ladder[1:] + ladder[-2::-1] + ladder[1:-1]


def prove(path):
    lines = path.read_text().splitlines()
    register = re.fullmatch(r"qreg r\[(\d+)\];", lines[3])
    if not register:
        raise ValueError(f"Unexpected search register in {path}")
    width = int(register[1])
    if lines[:5] != ["OPENQASM 2.0;", 'include "qelib1.inc";', f"qreg anc[{width - 2}];",
                     f"qreg r[{width}];", "qreg ph_ase[1];"]:
        raise ValueError(f"Unexpected Grover declarations in {path}")
    data_wires = {"ph_ase[0]", *(f"r[{i}]" for i in range(width))}
    gates = []
    for line in lines[5:]:
        gate = re.fullmatch(r"(h|x|ccx) ([\w\[\],]+);", line)
        if not gate:
            raise ValueError(f"Unexpected gate in {path}: {line}")
        op, args = gate.groups()
        wires = tuple(args.split(","))
        if op != "ccx" and (len(wires) != 1 or wires[0] not in data_wires):
            raise ValueError(f"Unexpected one-qubit gate in {path}: {line}")
        gates.append((op, wires))

    ccx_positions = [index for index, (op, _) in enumerate(gates) if op == "ccx"]
    offset = blocks = 0
    for controls, target in cycle(((width, "ph_ase[0]"), (width - 1, f"r[{width - 1}]"))):
        expected = mcx_block(controls, target)
        positions = ccx_positions[offset:offset + len(expected)]
        if [gates[index][1] for index in positions] != expected:
            raise ValueError(f"Unexpected MCX ladder in {path}, block {blocks + 1}")
        uses = {}
        for index in positions:
            for wire in gates[index][1]:
                uses.setdefault(wire, []).append(index)
        # A local gate commutes to the beginning or end of this ladder if it
        # occurs before the first or after the last ladder gate on its wire.
        for index in range(positions[0], positions[-1] + 1):
            op, wires = gates[index]
            if op != "ccx":
                touched = uses.get(wires[0], [])
                if touched and touched[0] < index < touched[-1]:
                    raise ValueError(f"Cannot move a one-qubit gate outside the ladder in {path}, gate {index + 1}")
        blocks += 1
        offset += len(expected)
        if offset == len(ccx_positions):
            break
    if blocks % 2:
        raise ValueError(f"Missing Grover diffusion block in {path}")
    return blocks // 2, width - 2


if __name__ == "__main__":
    manifest = json.loads(MANIFEST.read_text())
    originals = dict.fromkeys(case["qasm_path"] for case in manifest["multi_target_cases"]
                              if case["family"] in ("Grover", "Grover_r1"))
    for qasm in originals:
        rounds, ancillas = prove(SUITE / qasm)
        print(f"{qasm}: {rounds} rounds, all {ancillas} borrowed ancillas are dirty-safe")
