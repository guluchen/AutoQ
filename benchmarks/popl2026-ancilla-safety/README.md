# Parameterized ancilla safety

The examples use the exact circuit WTTs from *Parameterized Verification of
Quantum Circuits* (POPL 2026), commit
`e3a4718166069086a4923b48dfda7ae2f944a72e` of
[AutoQ-Para](https://github.com/QuantumFIT/AutoQ-Para). The benchmark reuses
the QFlow adapter and its exact native runtime, including its documented
odd-rescale arithmetic correction. The artifact's Hamiltonian cases consist
of one round of the WTT stages in its experiment driver.

The role layouts constrain the full regular family of widths. Every data
input is a computational-basis input, and each selected role is recorded as a
color together with its input bit. The checker executes the WTTs, exports
the resulting SWTA in AutoQ's general JSON format, and checks that projecting
out forbidden output amplitudes leaves the function unchanged. The basis test
projects onto the original dirty bits. The uniform-superposition test uses
Hadamards on every selected wire and projects onto zero. Both projections
retain zero-coefficient structural successors. The two tests establish dirty
safety for all admitted words and all widths when both succeed. The clean
test independently initializes every selected wire to zero.

A failed family test establishes a violation at some admitted width. For Grover,
the intermediate workspace and final phase wire are distinguished. The Adder
carry-out and QECC syndrome register are intended outputs, and the Heisenberg
endpoint is a candidate negative control because no ancilla is declared.
The unused first syndrome wire is a positive control.

The converted verification obligations are available in [`fixtures/`](fixtures/manifest.json).
For each of the eleven configurations, the manifest binds the clean, basis,
and uniform-superposition input, output, and projection automata by SHA-256.
The manifest also records the regular wire layout, color mapping, expected
verdicts, and upstream revision. To check a fixture directly using the pure
Python inclusion backend, run from the AutoQ repository root:

```bash
fixture=benchmarks/popl2026-ancilla-safety/fixtures/grover-direct-workspace/basis
python3 tools/swta_inclusion.py --equivalence "$fixture/output.json" "$fixture/projection.json"
```

This fixture check verifies the saved symbolic output. Reproduce the full
circuit execution with the commands below.

## Reproduce

From the AutoQ repository root, with Python 3.10+, a C++20 compiler, Git and GMP:

```bash
python3 benchmarks/popl2026-ancilla-safety/qflow/setup.py
python3 -B benchmarks/popl2026-ancilla-safety/verify_with_limits.py \
  --output-dir build/parameterized-ancilla-single --timeout 600 --memory-gib 12
```

An existing QFlow installation is usable with `--qflow-root /path/to/qflow`.
Select specific configurations with repeated `--case` options. Each result
is cross-checked using the native functional-equivalence implementation and
the general AutoQ invariant checker. The saved manifest records benchmark
provenance, role layouts, input-bit color mapping, expected results and hashes.

The standard JSON inputs, outputs and projections are written under each case
and check directory. For example, the two output automata below can be checked
directly with AutoQ's general inclusion implementation after the run:

```bash
python3 tools/swta_inclusion.py --equivalence \
  build/parameterized-ancilla-single/grover-direct-workspace/grover-direct-workspace/basis/output.json \
  build/parameterized-ancilla-single/grover-direct-workspace/grover-direct-workspace/basis/projection.json
```

The invariant checker uses its cyclic worklist strategy, independently of a
maximum qubit count. The summary and per-mode JSON files include input and
output automaton sizes, execution, verification and entailment times, and the
native cross-check verdict. The measured primary verification time excludes
the independent cross-check and the export of result files. The bounded driver runs one measurement per configuration, then produces aggregate JSON, Markdown and a LaTeX table.
