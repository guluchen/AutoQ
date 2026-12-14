"""Build dirty-safe Grover variants of the pinned AutoQ examples."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


UPSTREAM = "https://github.com/fmlab-iis/AutoQ"
COMMIT = "e216621d0f955f92715475ccaef96acd6945f29d"
HERE = Path(__file__).resolve().parent
SIZES = range(2, 22)
GATE = re.compile(r"(h|x|ccx|cz) (qubits\[\d+\](?:, qubits\[\d+\])*)\s*;")
LOOP = re.compile(r"for int \w+ in \[(\d+):(\d+)\] \{")


def gate(name, *wires):
    return name + " " + ", ".join(f"qubits[{wire}]" for wire in wires) + ";"


def dirty_mcx(controls, borrowed, target):
    if len(controls) == 2:
        return [gate("ccx", *controls, target)]
    assert len(borrowed) == len(controls) - 2
    ladder = [gate("ccx", controls[0], controls[1], borrowed[0])]
    ladder.extend(gate("ccx", controls[i + 1], borrowed[i - 1], borrowed[i]) for i in range(1, len(borrowed)))
    ladder.append(gate("ccx", controls[-1], borrowed[-1], target))
    # The two target flips cancel the incoming borrowed-bit contribution.
    return ladder[::-1] + ladder[1:] + ladder[-2::-1] + ladder[1:-1]


def gates_executed(lines):
    total, repeats = 0, 1
    for line in lines:
        if match := LOOP.fullmatch(line):
            repeats = int(match[2]) - int(match[1]) + 1
        elif line == "}":
            repeats = 1
        elif GATE.fullmatch(line):
            total += repeats
    return total


def rebuild(source, search_qubits):
    lines = [line.split("//", 1)[0].strip() for line in source.decode().splitlines()]
    lines = [line for line in lines if line]
    n = search_qubits
    qubits = 2 * n - 1
    if lines[:3] != ["OPENQASM 2.0;", 'include "qelib1.inc";', f"qreg qubits[{qubits}];"]:
        raise ValueError(f"Unexpected Grover declarations for size {n}")
    work = list(range(n, 2 * n - 2))
    if not work:
        return None, 0, gates_executed(lines), None
    compute = [gate("ccx", 0, 1, work[0])]
    compute.extend(gate("ccx", work[i - 1], i + 1, work[i]) for i in range(1, len(work)))
    phase = gate("cz", work[-1], n - 1)
    clean_block = compute + [phase] + compute[::-1]
    toggle = dirty_mcx(list(range(n - 1)), work[:-1], work[-1])
    # M; CZ; M; CZ leaves the work register unchanged and applies the
    # desired phase independent of every incoming borrowed value.
    dirty_block = toggle + [phase] + toggle + [phase]
    output, cursor, blocks, repeats = lines[:3], 3, 0, 1
    while cursor < len(lines):
        line = lines[cursor]
        if lines[cursor:cursor + len(clean_block)] == clean_block:
            output.extend(dirty_block)
            cursor += len(clean_block)
            blocks += repeats
            continue
        if match := LOOP.fullmatch(line):
            repeats = int(match[2]) - int(match[1]) + 1
        elif line == "}":
            repeats = 1
        else:
            match = GATE.fullmatch(line)
            if not match or match[1] not in ("h", "x") or any(
                    int(wire) in work or int(wire) >= qubits for wire in re.findall(r"\[(\d+)\]", match[2])):
                raise ValueError(f"Unexpected Grover operation for size {n}: {line}")
        output.append(line)
        cursor += 1
    if not blocks or blocks % 2:
        raise ValueError(f"Expected oracle and diffusion pairs for size {n}")
    return ("\n".join(output) + "\n").encode(), blocks // 2, gates_executed(lines), gates_executed(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream_checkout", type=Path, help=f"local Git checkout containing {COMMIT}")
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()

    def source_file(path):
        return subprocess.check_output(["git", "-C", str(args.upstream_checkout), "show", f"{COMMIT}:{path}"])

    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    (output / "LICENSE").write_bytes(source_file("LICENSE"))
    cases = []
    sources = [(f"{n:02d}", n, f"benchmarks/all/Grover/{n:02d}/circuit.qasm") for n in SIZES]
    sources.append(("GroverFor", 3, "unit_tests/testcase/GroverFor/circuit.qasm"))
    for key, n, path in sources:
        original = source_file(path)
        dirty, rounds, source_gates, dirty_gates = rebuild(original, n)
        original_path = f"original/{key}.qasm"
        dirty_path = f"dirty/{key}.qasm" if dirty else None
        for relative, content in ((original_path, original), (dirty_path, dirty)):
            if relative is not None:
                destination = output / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)
        cases.append({
            "id": key, "search_qubits": n, "total_qubits": 2 * n - 1,
            "dirty_targets": [f"qubits[{i}]" for i in range(n, 2 * n - 2)],
            "rounds": rounds if dirty else 1, "original_gates": source_gates, "dirty_gates": dirty_gates,
            "upstream_path": path, "original_qasm": original_path, "original_sha256": sha256(original).hexdigest(),
            "dirty_qasm": dirty_path, "dirty_sha256": sha256(dirty).hexdigest() if dirty else None,
            "expected_dirty": "SAFE" if dirty else None,
        })
        print(key, n, source_gates, dirty_gates, flush=True)
    (output / "manifest.json").write_text(json.dumps({
        "repository": UPSTREAM, "commit": COMMIT, "cases": cases,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
