# CAV 2026 ancilla safety benchmarks

## Single-target and full-register comparison

`compare_full_register.py` runs RQ1 on the 57 distinct circuits (using the
same nine rotation-adjusted variants where applicable) and RQ2 on every one
of the 51 circuits with a dedicated `anc` register. RQ2 checks the entire
register. It compares AutoQ Single, Two, Two-Selector and 2m against serial
QCEC and Quokka#, including clean checks for RQ1. The default budget is 600
seconds and 12 GiB per attempt, with one measurement per configuration.
Every selected circuit is attempted by every applicable method, even after
a smaller instance reaches a resource limit. The driver generates CSV, Markdown and LaTeX tables
from the new measurements.

```sh
python3 benchmarks/cav2026-ancilla-safety/compare_full_register.py \
  --autoq build/cli/autoq --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/full-register-comparison --timeout 600
```

Use `--suite rq1` or `--suite rq2` for an individual experiment, `--smoke`
for a quick check, and `--resume` with the same inputs and tool versions to
continue an interrupted run.

The suite contains 57 byte-identical original OpenQASM 2.0 circuits from *Formal Verification of Quantum Ancilla Safety*. It uses all 51 Appendix Table 3 cases and six Bridge error cases from Table 1. The manifest preserves the original case IDs, aliases, targets, gate and qubit counts, expected verdicts, and Git blob and SHA-256 hashes. [Case manifest](manifest.json) · [Paper](https://doi.org/10.1007/978-3-032-32537-2_16)

## Suites

| Manifest suite | Cases | Inputs and targets |
|---|---:|---|
| `original_single_target` | 57 | Original QASM and the artifact's published target per case |
| `supported_gate_single_target` | 57 | 48 original circuits plus nine rotation variants, using the same targets |
| `rotation_variants` | 9 | The nine replacements measured by all tools |
| `multi_target_dirty` | 21 | MCX, Adder, full Grover, and one-round Grover, checking the first 2, 4, or 8 wires of `anc` when available |
| [`large_dirty`](large-dirty/manifest.json) | 15 | Synthetic identity (1, 8, 16, 32, 48 dirty targets), borrowed MCX and its phase-leak variant (1, 4, 8, 12, 16 each) |

Each single-target entry gives a register reference and a zero-based flat index. The multi-target configurations reuse the original QASM and list their selected wires explicitly. Clean results are recorded separately from dirty results. For example, Reqomp-MCX is clean-safe and has a dirty phase error. The multi-target configurations record the dirty verification result and its independent reference check.

The six Bridge variants replace decimal-angle rotations with supported gates while preserving the expected defect class. The three Identity variants replace each `rx(-pi/4)` with `h; tdg; h` on the same wire, preserving the operation up to global phase. Original and variant paths and hashes are recorded separately. The three Identity originals use a rotation that assertion-enabled FiveTuple builds reject.

### Multi-target Grover cases

| Circuit | Total qubits | Declared borrowed ancillas | Target counts |
|---|---:|---:|---|
| Full Grover | 7 | 2 | 2 |
| Full Grover | 11 | 4 | 2, 4 |
| Full Grover | 19 | 8 | 2, 4, 8 |
| One-round Grover | 99 | 48 | 2, 4, 8 |

These nine configurations use the original CAV 2026 QASM. To verify the dirty-safe expectations, the checker identifies the borrowed-bit Toffoli ladders in each oracle and diffusion step and checks that the interleaved single-qubit gates can commute outside those ladders. The two flips on each MCX target cancel its dependence on the borrowed input bits, and the ladder restores the borrowed register. The remaining gates act on the search or phase wires. [Structure checker](check_grover_dirty.py)

## Run a case

Run the following from the AutoQ repository root after building AutoQ. Paths in `manifest.json` are relative to this benchmark directory.

```bash
case_dir=benchmarks/cav2026-ancilla-safety
mcx="$case_dir/benchmark_for_tables/table3/MCX_n100_total199.qasm"
./build/cli/autoq ancilla "$mcx" --clean 'anc[0]' --stats-json
./build/cli/autoq ancilla "$mcx" --dirty 'anc[0],anc[1]' --dirty-method single --stats-json
./build/cli/autoq ancilla "$mcx" --dirty 'anc[0],anc[1]' --dirty-method single --decompose-dirty-shift --stats-json
./build/cli/autoq ancilla "$mcx" --dirty 'anc[0],anc[1]' --dirty-method 2m --stats-json

variant="$case_dir/rotation-variants/benchmark_for_tables/table1/ghz_phase_bridge_n6_total11.qasm"
./build/cli/autoq ancilla "$variant" --dirty 'anc[0]' --stats-json
```

The MCX checks above should pass. The two `single` commands use one entailment and the same qubit order. The default applies the cyclic shifts P and P† directly to the SWTA (`autoq-single-p` in the measurement records); `--decompose-dirty-shift` replaces them with their gate decomposition (`autoq-single`). The Bridge Phase Error variant should fail the dirty check. AutoQ reports a binary verdict. The manifest preserves the expected error classes for tools that distinguish them.

The cross-tool evaluation used a 180-second wall-clock budget and a sampled 12 GiB process-tree memory cap per case and method. The original artifact's limits remain recorded in the original case metadata.

## Rerun the evaluation and generate the tables

### Compare the three AutoQ dirty-check strategies

Build AutoQ, then run the AutoQ-only comparison from the repository root:

```bash
python3 -B benchmarks/cav2026-ancilla-safety/compare_dirty_methods.py \
  --output-dir build/dirty-method-comparison
```

This reruns the direct-shift single-entailment method, the new two register-wide entailments (`--dirty-method two`), and the per-wire `2m` method. It includes all CAV originals, rotation variants, multi-target configurations, synthetic large-dirty cases and repaired AutoQ `Grover/04` through `Grover/17`. The defaults are 180 seconds for CAV and synthetic cases, 600 seconds for the AutoQ Grover series and 12 GiB of sampled process-tree RSS per attempt. Use `--suite multi` for only the CAV and synthetic cases with two or more dirty targets, `--suite cav` or `--suite grover` for one part, `--grover-range 4 12` for a smaller Grover range, or `--smoke` for a quick check. Use `--resume` with matching options and executable to continue an interrupted run.

The output directory contains `REPORT.md`, `measurements.csv`, `attempts.jsonl`, `summary.json`, metadata and per-attempt logs. The logs and JSONL record the two new obligations separately as `Z-all` and `X-all`.

### Set up the tools

Run these commands from the AutoQ repository root on macOS or Linux, using Python 3.11 or later. Build AutoQ in Release mode with `make release` after installing its dependencies. The binary must support `--decompose-dirty-shift`. The cross-tool setup below is optional. The source checkout below provides Quokka# and GPMC. If you already have the pinned checkout, set `artifact` to its absolute path and skip the clone and checkout commands. [AutoQ build instructions](../../README.md#build-and-run) · [Artifact build instructions](https://github.com/veriq-toolkit/Ancilla-Safety/blob/dfbc52645fe7381be66392661740e2be3425a4a9/README.md)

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

With all tools installed, the first sweep runs 135 attempts. It measures five methods for each of the 21 MCX, Adder, and Grover configurations and two AutoQ single-check variants for each of the 15 synthetic cases. The default limits are 180 seconds and 12 GiB of sampled process-tree RSS per attempt.

The output directory contains `multi-target-ancilla-table.tex`, `attempts.jsonl`, `metadata.json`, `summary.json`, and per-attempt logs. With `--pdf`, Tectonic also writes `build/ancilla-multi-target/multi-target-ancilla-table.pdf`. Omit `--pdf` to generate LaTeX without Tectonic.

For a quick check, add `--smoke --timeout 15` and change the output directory to `build/ancilla-multi-target-smoke`. This runs the 199-qubit MCX and the 7-qubit Grover with two targets each, plus one case from each synthetic workload. If a run is interrupted, repeat its command with `--resume` and the same output directory and options.

### Compare tools on the AutoQ Grover series

Use the same dependency setup as above. The `--autoq-grover` mode selects the repaired AutoQ Grover circuits and checks every work wire together. Its default range is `04:17`, the range in the recorded scaling sweep. You can also specify a range such as `--autoq-grover 13:17`.

```bash
python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --autoq-grover \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/autoq-grover-comparison \
  --pdf
```

The default first sweep has 70 attempts when all five methods are available. Each method gets 600 seconds per circuit, and the comparison continues through the selected range after a timeout. Use `--smoke --timeout 15` to check the first size in the range, or pass `--resume` with the same options and output directory to continue a partial comparison. The report is `multi-target-ancilla-table.tex` and, with `--pdf`, the matching PDF. For a single AutoQ mode that stops at the first limit, use the separate scaling runner. [Scaling runner and published sweep](../autoq-grover-dirty/README.md#run-the-scaling-experiment)

### Reproduce both tables

```bash
python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/ancilla-benchmark-tables
```

This runs AutoQ, serial QCEC, and Quokka# on all 57 original circuits and nine gate variants. It also runs the 21 multi-target configurations and separately profiles the six and 25 Grover rounds. With all tools installed, the CAV cases account for 633 attempts in the first sweep. The runner repeats each case and property up to twice if all scheduled methods complete correctly in under 30 seconds on the first sweep. The default limits are 180 seconds and 12 GiB sampled process-tree RSS per attempt. Set `--timeout SECONDS` to change the per-attempt deadline. A full run can take hours.

GPMC is Quokka#'s solver, not QCEC. The runner can find an installed Quokka# package and a `gpmc` executable on `PATH` without either path flag. If a baseline's dependencies are missing, the runner warns, skips that baseline, and shows dashes in its table cells. AutoQ and any available baseline still run. Start a fresh run if you install a missing tool later.

The synthetic cases come from the [dirty-shift benchmark driver](../../tools/benchmark_dirty_shift.py). They add 30 first-sweep attempts beyond the 633 cross-tool attempts when all tools are installed. They compare just the two AutoQ single-check variants on the same qubit order. Both MCX variants include a separate clean target; the phase-leak circuits are expected to fail the joint check.

The output directory contains `ancilla-benchmark-tables.tex`, `multi-target-ancilla-table.tex` (including the separate larger-set table), the newly measured `attempts.jsonl`, `grover-round-profile.json`, the tool and input metadata, and per-attempt logs. Add `--pdf` to compile both PDFs with Tectonic. Use `--smoke` with a separate output directory to test the entire pipeline on a small subset. Use `--resume` with the same scripts, inputs, options, and output directory to skip recorded attempts. Use a fresh directory for an independent run or when upgrading from an earlier benchmark suite.

### Compare the one-, two-, and 2m-entailment methods with external baselines

Use `compare_dirty_methods.py` to measure the three AutoQ variants and
`compare_external_baselines.py` to measure QCEC and Quokka# on the same
33 multi-target configurations (21 CAV circuits and 12 synthetic cases).
Run each command from the AutoQ repository root after the dependency setup above.

```bash
python3 benchmarks/cav2026-ancilla-safety/compare_dirty_methods.py \
  --suite multi --output-dir build/dirty-method-multi-comparison
python3 benchmarks/cav2026-ancilla-safety/compare_external_baselines.py \
  --suite multi --output-dir build/dirty-method-multi-baselines \
  --quokka "$artifact/quokka_sharp" \
  --gpmc "$artifact/third_party/GPMC/bin/gpmc"
```

Both runners use a 180-second shared deadline and 12 GiB RSS cap by default.
To reproduce the 14-size AutoQ Grover comparison, use `--suite grover`,
`--repetitions 1`, and a fresh output directory for each runner. For the
external baseline runner, also add `--timeout 600`. The mixed clean/dirty
synthetic cases constrain the clean wires to zero in Quokka#'s pre- and
postconditions. QCEC checks preservation of the clean-zero subspace and
conjugates by each dirty Pauli conditioned on that subspace.
The external Grover scaling runner stops each method at its first resource
limit. Larger sizes are not run for that method. Pass `--keep-going` to
measure every size even after a resource limit.

Both runners save the raw attempts, including the target lists, circuit
hashes, resource limits, completed obligations and wall times. The external
baseline runner optionally accepts `--method qcec` or `--method quokka`
to run each tool separately.

## Provenance

The source is `veriq-toolkit/Ancilla-Safety` at commit `dfbc52645fe7381be66392661740e2be3425a4a9`. The upstream manifest covers the entire paper artifact, including cases outside this curated suite. [Pinned source](https://github.com/veriq-toolkit/Ancilla-Safety/tree/dfbc52645fe7381be66392661740e2be3425a4a9) · [Upstream manifest copy](ae/manifest.json) · [MIT license](LICENSE) · [Upstream notices](NOTICE.md)
