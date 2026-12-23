# Ancilla-safety paper experiments

The evaluation in *Checking Clean and Dirty Ancillas with Synchronized Weighted Tree Automata* is organized below. Paths in the inventory files are relative to the AutoQ repository root. RQ1 and RQ2 share the original QASM files; the inventory records the exact circuit hash and verification target configuration for each experiment.

| Research question | Benchmark inventory | Published yfclab2 measurements |
| --- | --- | --- |
| RQ1 — Single-ancilla safety, 57 circuits, 513 measurements | [RQ1 manifest](rq1/manifest.json) | [CSV](rq1/results-yfclab2.csv), [per-attempt records](rq1/measurements-yfclab2.jsonl.gz), [table](rq1/table-yfclab2.md), [LaTeX](rq1/table-yfclab2.tex) |
| RQ2 — Multiple dirty ancillas, 51 circuits, 306 measurements | [RQ2 manifest](rq2/manifest.json) | [CSV](rq2/results-yfclab2.csv), [per-attempt records](rq2/measurements-yfclab2.jsonl.gz), [table](rq2/table-yfclab2.md), [LaTeX](rq2/table-yfclab2.tex) |
| RQ3 — Parameterized safety, 11 configurations, 33 entailments | [RQ3 manifest](rq3/manifest.json) | [per-check JSON](rq3/results-yfclab2.json), [summary LaTeX](rq3/parameterized-summary.tex), [per-entailment LaTeX](rq3/parameterized-phases.tex) |

The [RQ1 specification samples](rq1/specifications/index.json) contain the smallest circuit of each of the ten families (70 pre/post pairs). The [RQ2 specification samples](rq2/specifications/index.json) contain the smallest circuit of each of the eight families (1,766 pairs, with `2m` product specifications stored compactly). The [RQ3 specification index](rq3/specifications/index.json) links all 33 symbolic obligations. Other fixed-width specifications can be generated on demand from the inventories.

RQ1 uses all 57 distinct CAV 2026 main and appendix circuits, verifying the designated single target in the artifact. Nine circuits use supported-angle variants. RQ2 uses every one of the 51 circuits that declares a dedicated ancilla register and checks all of its ancillas as dirty. RQ3 uses the five POPL 2026 parameterized circuit families, with eleven candidate ancilla-role configurations and no finite-width enumeration. The original data and modified variants are retained in the [CAV source suite](../cav2026-ancilla-safety/manifest.json); the RQ3 proof fixtures and their hashes are in the [symbolic source suite](../popl2026-ancilla-safety/fixtures/manifest.json).

The compressed JSONL records retain the per-entailment verdicts, execution and inclusion times, and automaton sizes. Machine-specific command paths and stderr tails were removed from the distributed copies.

The reference measurements were collected using AutoQ revision `6699421bb3f41e807240a6f50075b28cfa8a7816`, MQT QCEC 3.12.0, and Quokka# 2.7.5, on a Linux server with two AMD EPYC 7742 processors, 128 physical cores, 256 logical CPUs, and 2 TiB RAM. Each job had a 600-second wall-clock deadline and 12 GiB sampled process-group RSS limit. RQ1 and RQ2 ran in one campaign with up to 128 single-threaded jobs pinned to distinct physical cores. The RQ3 configurations ran sequentially. [Recorded provenance](yfclab2-provenance.json) includes hashes and the measured campaign duration.

## Build and install tools

Run from the AutoQ repository root, with a C++20 compiler, CMake, Boost, Z3, ANTLR C++ runtime, Git, Python 3.11 or later, and GMP. See [AutoQ build instructions](../../README.md#build-and-run). Use a clean checkout of the paper branch for reproduction.

```bash
git clone -b codex/clean-ancilla-color-inclusion https://github.com/guluchen/AutoQ.git
cd AutoQ
make release
```

The default executable is `build/cli/autoq`. The reference Linux build used system Z3 (`-DUSE_SYSTEM_Z3=ON`). For the particular Boost 1.90 installation on yfclab2, the [recorded build compatibility patch](linux-build-compatibility.patch) disables the unit-test-only link dependencies in the isolated release build. The verification source is unchanged by that patch.

Install the two comparison tools from the pinned artifact and package versions. This setup also supplies GPMC, the weighted model counter used by Quokka#.

```bash
artifact="$PWD/../Ancilla-Safety"
git clone https://github.com/veriq-toolkit/Ancilla-Safety.git "$artifact"
git -C "$artifact" checkout --detach dfbc52645fe7381be66392661740e2be3425a4a9
git -C "$artifact" submodule update --init --recursive
python3 -m venv build/ancilla-venv
source build/ancilla-venv/bin/activate
python -m pip install 'mqt.qcec==3.12.0' 'qiskit==2.6.3' "$artifact/quokka_sharp"
(cd "$artifact/third_party/GPMC" && sh ./build.sh r)
```

For CMake 4, GPMC's older CMake project may require the compatibility flag `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` when configuring, followed by `cmake --build build` and copying `build/gpmc` to `bin/gpmc` in its source directory.

## RQ1 and RQ2 — run the fixed-width experiments

Each command below creates fresh results and regenerates comparison tables from the new measurements. The default is serial. On Linux, set `--workers` to the number of permitted physical cores and ensure the aggregate per-job memory limits fit available RAM. Use `--autoq /path/to/autoq` for a different build.

```bash
python -B benchmarks/cav2026-ancilla-safety/compare_full_register.py \
  --suite rq1 --timeout 600 --memory-gib 12 \
  --quokka "$artifact/quokka_sharp" --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/paper-rq1

python -B benchmarks/cav2026-ancilla-safety/compare_full_register.py \
  --suite rq2 --timeout 600 --memory-gib 12 \
  --quokka "$artifact/quokka_sharp" --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/paper-rq2
```

Use the combined Linux campaign to reproduce the published scheduling policy. The [priority estimates](yfclab2-priorities.json) are historical timings used only to order tasks; they are never substituted for a measured result.

```bash
python -B benchmarks/cav2026-ancilla-safety/compare_full_register.py \
  --suite all --workers 128 --timeout 600 --memory-gib 12 \
  --priorities benchmarks/ancilla-paper/yfclab2-priorities.json \
  --quokka "$artifact/quokka_sharp" --gpmc "$artifact/third_party/GPMC/bin/gpmc" \
  --output-dir build/paper-fixed-width
```

Each run attempts every method on every selected circuit, including those following an earlier resource limit. The runner saves `cases.json`, `metadata.json`, `attempts.jsonl`, `measurements.csv`, `progress.json`, `campaign-summary.json`, method logs, and `rq1.tex`/`rq2.tex` and Markdown tables. The CSV includes expected and actual verdicts, end-to-end time, and separate measured gate execution and inclusion times. `TO` is a timeout and `MO` is a memory limit. Add `--smoke` and use a fresh output directory for a quick test on one minimum-size circuit per suite. Pass `--resume` with identical options and output directory to continue an interrupted run.

## RQ3 — run the parameterized experiments

Build the WTT implementation using the pinned [AutoQ-Para adapter](../popl2026-ancilla-safety/README.md). Run the native WTT execution and the general SWTA invariant checker for all admitted widths.

```bash
python -B benchmarks/popl2026-ancilla-safety/qflow/setup.py
python -B benchmarks/popl2026-ancilla-safety/verify_with_limits.py \
  --output-dir build/paper-rq3 --timeout 600 --memory-gib 12
```

The runner saves `timings.json`, `summary.json`, `parameterized-table.tex`, `parameterized-summary.tex`, `parameterized-phases.tex`, the Markdown report, and the generated `input.json`, `output.json`, and `projection.json` for each of the eleven configurations and three checks. These report clean, basis, and uniform-superposition safety, expected results, exact SWTA sizes, WTT execution and entailment times. Use `--case grover-direct-workspace`, for example, to run one configuration or `--resume` to continue an interrupted campaign. The regular layouts and all checked-in inputs and projections are linked in the [RQ3 manifest](rq3/manifest.json).

## Inspect the fixed-width specifications

The `generate_specifications.py` script reads the RQ1 or RQ2 inventory, checks the QASM hash, and exports the selected method's obligations after qubit ordering. It uses `--dump-swta-only` so it does not perform gate execution or entailment. The example generates the selector-combined specification for the largest MCX circuit and separately generates the two individual checks of `anc[123]` in that circuit.

```bash
python -B benchmarks/ancilla-paper/generate_specifications.py \
  --case rq2_appendix_mcx_9999 --method two-selector --output-dir build/inspect-mcx
python -B benchmarks/ancilla-paper/generate_specifications.py \
  --case rq2_appendix_mcx_9999 --method 2m --target 'anc[123]' --output-dir build/inspect-mcx
```

Omit `--method` to export every AutoQ method for that case. The script writes under `OUTPUT/rq1/specifications/CASE/METHOD` or `OUTPUT/rq2/specifications/CASE/METHOD`. To regenerate the published sample collections, specify `--suite rq1 --smallest-per-family` or `--suite rq2 --smallest-per-family` instead of `--case`, and choose a fresh output directory.

For direct CLI use, `--dump-swta DIR` writes the exact generated specifications after qubit ordering and before execution. Select ancilla wires explicitly as in the inventories. The example generates the two register-wide obligations of the complete ancilla register of the seven-qubit Grover circuit.

```bash
build/cli/autoq ancilla \
  benchmarks/cav2026-ancilla-safety/benchmark_for_tables/table3/grover_n4_total7.qasm \
  --dirty 'anc[0],anc[1]' --dirty-method two --dump-swta build/inspect-grover --dump-swta-only
```

Each entailment has its own `check-1`, `check-2`, etc. directory with `pre.swta.json`, `post.swta.json`, and `check.json`. A `Two` verification therefore writes two directories, `2m` writes two per dirty target, and `Single` and `Two-Sel.` each write one. The third file identifies the target, check basis, original circuit width and the zero-based mapping from original or wrapper-wire indices to SWTA levels (empty means identity). The format preserves exact rational cyclotomic coefficients, color masks, and wildcard leaves. See the [export format](../../README.md#export-swta-specifications). Use a fresh directory for each run. The reference campaign ran without the export flag, so its timings exclude file-writing overhead.

### Materialize a compact RQ2 2m specification

The shared product graph and exact per-target ordering are stored in `2m/product-swta.jsonl` by default for a full RQ2 `2m` export. Every row identifies two obligations (Z then X) sharing the same pre/post product graph. The fixed-zero levels and the arithmetic runs of the original-wire-to-level permutation are stored exactly. To obtain ordinary standalone SWTA JSON for one obligation, use the materializer:

```bash
python -B benchmarks/ancilla-paper/materialize_2m.py \
  benchmarks/ancilla-paper/rq2/specifications/rq2_appendix_mcx_199/2m/product-swta.jsonl \
  --check 3 --output-dir build/inspect-mcx-check3
```

This produces the corresponding `check-3/pre.swta.json`, `post.swta.json`, and `check.json`. Use `--all` to expand every obligation in the pack, or `--expanded-2m` when initially generating a case to write the full files directly. Because full-register `2m` can involve thousands of large pairs, selecting an individual target or check avoids writing many redundant transitions.

For parameterized specifications, use the [RQ3 specification index](rq3/specifications/index.json): `input.json` is the precondition, `projection.json` is the postcondition, and `output.json` is the SWTA after WTT execution. To regenerate, select an individual configuration with `verify_with_limits.py --case CASE` as described in the RQ3 section.

Regenerate the three inventory files from the checked-in source suites with `python3 -B benchmarks/ancilla-paper/prepare_manifests.py`.
