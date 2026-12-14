# AutoQ Grover with dirty ancillas

The original QASM covers AutoQ's `benchmarks/all/Grover/02` through `Grover/21` and its separate `GroverFor` fixture. The numeric directory name is the number of search qubits. A circuit with `n` search qubits has `2n-1` total qubits, including `n-2` work wires and one phase wire. `Grover/02` has no work wires. Every other input has a dirty-safe variant using the same qubits and Grover rounds. [Pinned AutoQ benchmark tree](https://github.com/fmlab-iis/AutoQ/tree/e216621d0f955f92715475ccaef96acd6945f29d/benchmarks/all/Grover) · [Manifest](manifest.json) · [Source license](LICENSE)

## Dirty-safe transformation

The generator checks the exact compute–CZ–uncompute pattern in every oracle and diffusion block. It replaces that block with `M; CZ; M; CZ`, where `M` is a borrowed-bit MCX on the final work wire. `M` uses the remaining work wires and restores them. The first CZ uses the toggled value, and the second CZ cancels the phase from the incoming value after the second `M` restores that wire. The remaining phase is the original controlled phase. Thus the block acts as identity on the entire work register and preserves the original action on the other wires when the work wires start at zero. This is a constructive phase cancellation. CAV 2026 provides the dirty-safety criterion and the equivalent per-target Pauli checks. [CAV 2026 verification method](https://arxiv.org/html/2608.13099v1#S4)

The manifest records the source commit, both SHA-256 hashes, the gate counts with finite loops unrolled for counting, and the complete dirty target list. The static QASM retains the source's loop structure where present.

## Run the scaling experiment

Build AutoQ in Release mode and run from the repository root:

```bash
python3 -B benchmarks/autoq-grover-dirty/run_scaling.py \
  --start 4 --timeout 600 --output-dir build/autoq-grover-dirty-scaling
```

This runs the default SWTA single-entailment mode sequentially, with every work wire selected as dirty. It stops at the first timeout, memory limit, or unexpected verdict. The defaults are 600 seconds and 12 GiB sampled process-tree RSS per attempt. The output includes `attempts.jsonl`, per-case logs with the last entered phase, and the binary and input hashes. To resume after an interruption, use the same command and add `--resume`. A new output directory starts a fresh sweep.

In the recorded sweep, `Grover/16` returned SAFE in 409.908279 seconds and `Grover/17` reached the 600-second limit during gate execution. [Report and measurement data](results/scaling-600s/README.md)

For a direct check of `Grover/04` with the CAV 2026 per-target strategy:

```bash
./build/cli/autoq ancilla benchmarks/autoq-grover-dirty/dirty/04.qasm \
  --dirty 'qubits[4],qubits[5]' --dirty-method 2m --stats-json
```

To regenerate the files, fetch the pinned commit in an upstream AutoQ checkout and pass that checkout to `make_dirty.py`.

Run the multi-target script with `--autoq-grover` to compare both AutoQ single variants, AutoQ 2m, QCEC, and Quokka# on a fixed range of these same circuits. [Cross-tool reproduction command](../cav2026-ancilla-safety/README.md#compare-tools-on-the-autoq-grover-series)
