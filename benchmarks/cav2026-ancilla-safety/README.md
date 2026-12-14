# CAV 2026 ancilla safety benchmarks

The suite contains 57 byte-identical original OpenQASM 2.0 circuits from *Formal Verification of Quantum Ancilla Safety*. It uses all 51 Appendix Table 3 cases and six Bridge error cases from Table 1. The manifest preserves the original case IDs, aliases, targets, gate and qubit counts, expected verdicts, and Git blob and SHA-256 hashes. [Case manifest](manifest.json) · [Paper](https://doi.org/10.1007/978-3-032-32537-2_16)

## Suites

| Manifest suite | Cases | Inputs and targets |
|---|---:|---|
| `original_single_target` | 57 | Original QASM and the artifact's published target per case |
| `supported_gate_single_target` | 57 | 48 original circuits plus nine rotation variants, using the same targets |
| `rotation_variants` | 9 | The nine replacements measured by all tools |
| `multi_target_dirty` | 12 | MCX at 199 and 999 qubits and Adder at 599 and 1,499 qubits, each checking the first 2, 4, or 8 wires of `anc` |

Each single-target entry gives a register reference and a zero-based flat index. The multi-target configurations reuse the original QASM and list their selected wires explicitly. Clean results are recorded separately from dirty results. For example, Reqomp-MCX is clean-safe and has a dirty phase error. The multi-target configurations record the dirty verification result and its independent reference check.

The six Bridge variants replace decimal-angle rotations with supported gates while preserving the expected defect class. The three Identity variants replace each `rx(-pi/4)` with `h; tdg; h` on the same wire, preserving the operation up to global phase. Original and variant paths and hashes are recorded separately. The three Identity originals use a rotation that assertion-enabled FiveTuple builds reject.

## Run a case

Run the following from the AutoQ repository root after building AutoQ. Paths in `manifest.json` are relative to this benchmark directory.

```bash
case_dir=benchmarks/cav2026-ancilla-safety
mcx="$case_dir/benchmark_for_tables/table3/MCX_n100_total199.qasm"
./build/cli/autoq ancilla "$mcx" --clean 'anc[0]' --stats-json
./build/cli/autoq ancilla "$mcx" --dirty 'anc[0],anc[1]' --dirty-method single --stats-json
./build/cli/autoq ancilla "$mcx" --dirty 'anc[0],anc[1]' --dirty-method 2m --stats-json

variant="$case_dir/rotation-variants/benchmark_for_tables/table1/ghz_phase_bridge_n6_total11.qasm"
./build/cli/autoq ancilla "$variant" --dirty 'anc[0]' --stats-json
```

The MCX checks above should pass. The Bridge Phase Error variant should fail the dirty check. AutoQ reports a binary verdict. The manifest preserves the expected error classes for tools that distinguish them.

The cross-tool evaluation used a 180-second wall-clock budget and a sampled 12 GiB process-tree memory cap per case and method. The original artifact's limits remain recorded in the original case metadata.

## Rerun the evaluation and generate the tables

### Set up the tools

Run these commands from the AutoQ repository root on macOS or Linux, using Python 3.11 or later. Build AutoQ in Release mode with `make release` after installing its dependencies. The source checkout below provides Quokka# and GPMC. If you already have the pinned checkout, set `artifact` to its absolute path and skip the clone and checkout commands. [AutoQ build instructions](../../README.md#build-and-run) · [Artifact build instructions](https://github.com/veriq-toolkit/Ancilla-Safety/blob/dfbc52645fe7381be66392661740e2be3425a4a9/README.md)

```bash
make release
artifact="$PWD/../Ancilla-Safety"
git clone https://github.com/veriq-toolkit/Ancilla-Safety.git "$artifact"
git -C "$artifact" checkout --detach dfbc52645fe7381be66392661740e2be3425a4a9

python3 -m venv build/ancilla-bench-venv
source build/ancilla-bench-venv/bin/activate
python3 -m pip install 'mqt.qcec==3.12.0' 'qiskit==2.6.3' "$artifact/quokka_sharp"
(
  cd "$artifact/third_party/GPMC" && sh ./build.sh r
)
```

### Reproduce only the multi-target table

Use the same shell as the setup step so the virtual environment and `artifact` variable are available. The command uses `build/cli/autoq` by default. Pass `--autoq /path/to/autoq` to select a different build.

```bash
python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --multi-target-only \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/ancilla-multi-target \
  --pdf
```

The first sweep runs 48 attempts. For each of the 12 MCX and Adder configurations, it measures AutoQ single, AutoQ 2m, serial QCEC, and Quokka#. The default limits are 180 seconds and 12 GiB of sampled process-tree RSS per attempt.

The output directory contains `multi-target-ancilla-table.tex`, `attempts.jsonl`, `metadata.json`, `summary.json`, and per-attempt logs. With `--pdf`, Tectonic also writes `build/ancilla-multi-target/multi-target-ancilla-table.pdf`. Omit `--pdf` to generate LaTeX without Tectonic.

For a quick check, add `--smoke` and change the output directory to `build/ancilla-multi-target-smoke`. This runs only the 199-qubit MCX with two targets. If a run is interrupted, repeat its command with `--resume` and the same output directory and options.

### Reproduce both tables

```bash
python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/ancilla-benchmark-tables
```

The full run covers 57 original circuits, nine gate variants, and 12 multi-target configurations. It also profiles the six and 25 Grover rounds. The first sweep has 510 attempts, and cases repeat up to twice if all methods for that property complete correctly in under 30 seconds on the first sweep. This run can take hours.

The output includes `ancilla-benchmark-tables.tex`, `multi-target-ancilla-table.tex`, and `grover-round-profile.json` alongside the measurements and logs. Add `--pdf` to compile both tables with Tectonic.

## Provenance

The source is `veriq-toolkit/Ancilla-Safety` at commit `dfbc52645fe7381be66392661740e2be3425a4a9`. The upstream manifest covers the entire paper artifact, including cases outside this curated suite. [Pinned source](https://github.com/veriq-toolkit/Ancilla-Safety/tree/dfbc52645fe7381be66392661740e2be3425a4a9) · [Upstream manifest copy](ae/manifest.json) · [MIT license](LICENSE) · [Upstream notices](NOTICE.md)
