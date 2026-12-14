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

Build AutoQ in Release mode and use Python 3.11 or later on macOS or Linux. Use the Quokka# source and GPMC bundled in the pinned Ancilla-Safety artifact. The original evaluation used MQT QCEC 3.12.0 and Qiskit 2.6.3. Install the Python dependencies in the environment used to launch the script. [Artifact build instructions](https://github.com/veriq-toolkit/Ancilla-Safety/blob/dfbc52645fe7381be66392661740e2be3425a4a9/README.md)

```bash
artifact=/path/to/pinned/Ancilla-Safety
python3 -m pip install 'mqt.qcec==3.12.0' 'qiskit==2.6.3' "$artifact/quokka_sharp"
(
  cd "$artifact/third_party/GPMC" && sh ./build.sh r
)

python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/ancilla-benchmark-tables
```

This runs AutoQ, serial QCEC, and Quokka# on all 57 original circuits and nine gate variants. It also runs the 12 multi-target configurations and separately profiles the six and 25 Grover rounds. The default first sweep has 510 tool attempts. It repeats each case and property up to twice if all methods complete correctly in under 30 seconds on the first sweep. The default limits are 180 seconds and 12 GiB sampled process-tree RSS per attempt. A full run can take hours.

The output directory contains `ancilla-benchmark-tables.tex`, `multi-target-ancilla-table.tex`, the newly measured `attempts.jsonl`, `grover-round-profile.json`, the tool and input metadata, and per-attempt logs. Add `--pdf` to compile both PDFs with Tectonic. Use `--smoke` with a separate output directory to test the entire pipeline on a small subset. Use `--resume` with the same inputs, options, and output directory to skip recorded attempts. Use a fresh directory to collect an independent run.

### Reproduce only the multi-target table

```bash
python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --multi-target-only \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/ancilla-multi-target \
  --pdf
```

The first sweep runs 48 attempts across the 12 MCX and Adder configurations and the four dirty modes. The report is `build/ancilla-multi-target/multi-target-ancilla-table.pdf` with a matching LaTeX source. Adding `--smoke` runs the 199-qubit MCX with two targets as a quick check.

## Provenance

The source is `veriq-toolkit/Ancilla-Safety` at commit `dfbc52645fe7381be66392661740e2be3425a4a9`. The upstream manifest covers the entire paper artifact, including cases outside this curated suite. [Pinned source](https://github.com/veriq-toolkit/Ancilla-Safety/tree/dfbc52645fe7381be66392661740e2be3425a4a9) · [Upstream manifest copy](ae/manifest.json) · [MIT license](LICENSE) · [Upstream notices](NOTICE.md)
