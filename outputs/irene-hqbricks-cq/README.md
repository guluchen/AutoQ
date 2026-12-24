# AutoQ CQ, IRENE, and HQbricks

This study checks observable classical–quantum channel equivalence under the input and output correspondences in the IRENE artifact. It covers the entire Hybrid-QASM and Qubit Reuse manifests, plus all three CaQR artifact entries that exercise qubit reuse. Two of those CaQR entries are copies of the same BV circuit pair. The two Hybrid-QASM RUS programs with unbounded loops appear in the raw results and are excluded from the bounded coverage denominator. The IRENE paper's pure-unitary suites, SQbricks collections and compiler-fuzzing experiments are outside these runs. [IRENE evaluation](https://arxiv.org/html/2609.36065v1#S4) · [Official benchmark manifests](https://github.com/WindOctober/Irene/tree/FSE-Ver/benchmarks)

## Results

| Suite | Bounded pairs | AutoQ + exact Choi | IRENE | HQbricks + exact Choi |
| --- | ---: | ---: | ---: | ---: |
| Hybrid-QASM | 24 | 15 | 23 | 17 |
| Qubit Reuse | 10 | 6 | 10 | 10 |
| CaQR with recorded qubit reuse | 3 | 3 | 3 | 3 |

All completed verdicts agree with the artifact labels. [Per-pair results](results.csv)
include time, worker RSS, status, and evidence for all 39 manifest entries.

- The two 10-hop teleportation pairs distinguish the positive case and a missing deep phase correction. IRENE returns EQ in 8.82 ms and NEQ in 23.44 ms. Both adapter pipelines time out at 60 seconds on both pairs. AutoQ times out on the first program's execution with about 1.1 GiB worker RSS. HQbricks times out on the first program's path export with about 8 MiB worker RSS.
- On the 10 Qubit Reuse pairs, AutoQ reaches the 6 GiB worker cap on variants 0006, 0008, 0009 and 0010. The largest input, variant 0010, has 16 qubits and is solved by IRENE and HQbricks in 8.35 ms and 18.85 ms. AutoQ solves one 10-qubit variant and reaches its cap on the other 10-qubit variant.
- IRENE and HQbricks check both inverse-QFT and MBQC pairs. AutoQ's gate emitter requires eighth-turn phases and reports the finer rotations as unsupported. IRENE also checks both amplitude-damping pairs with non-dyadic rotations. The IPE pair produces no verdict in any configuration.
- AutoQ checks magic-state injection and rejects its incorrect feedback version. The HQbricks export fails trace validation for both. IRENE decides both cases.
- For the 13 Hybrid-QASM pairs that all three pipelines decide, the median wall times are 18.00 ms for AutoQ, 8.65 ms for IRENE, and 17.39 ms for HQbricks. The 10-hop cases and the memory-limit observations are more informative about growth than these short common cases.

## What was measured

- IRENE uses the official Rust experiment worker from `FSE-Ver` at `4d5eec98331ef63188316bffa3b7554a0bd8c619`. Bitwuzla and cvc5 were on the worker search path.
- AutoQ uses the CQ executor based on `c961983f`, with this study's small C++ entry point for exporting the graph produced by sLSTA execution. Each side starts with a single-root concrete sLSTA. The experiment reads the resulting amplitudes and their classical histories.
- HQbricks uses the official OCaml HPS evaluator at `91bd1bd0225eeb4c76c73b09b948f8eb00c71cce` with its automatic rewrites enabled. The adapter implements deterministic classical assignment via the public symbolic memory API because the evaluator's `SetCReg` case is unfinished. It rebuilds the measured basis qubit when the common input format retains that qubit after a measurement. The official symbolic teleportation example also passed as a build and evaluator check. [HQbricks](https://github.com/Qbricks/hqbricks) · [HQbricks assertion semantics](https://arxiv.org/html/2604.24578v1#S8.SS2)
- AutoQ and HQbricks share the same exact Choi comparison. They receive the IRENE front end's lowered program and the manifest interfaces. The adapter prepares a maximally entangled input/reference pair for every arbitrary quantum input. It preserves a fresh bit for each measurement or reset outcome and coherently sums paths within a full history. Then it sums density contributions over hidden histories and traces out garbage qubits. Observable classical outcomes index separate density blocks. Every accepted density operator must have trace exactly one. This measures channel equality including probabilities. AutoQ's native same-color up-to-scale inclusion and HQbricks' native assertion procedures use different decision paths.
- The shared adapter represents coefficients in `Q(ζ32)`. Its AutoQ FiveTuple gate emitter is restricted to eighth-turn phases. Its HQbricks Clifford-k emitter accepts dyadic turns in `Q(ζ32)`. These restrictions and front-end lowering failures are reported in the CSV. Each reported NEQ has a native IRENE witness type or a differing exact Choi entry.
- One run per pair on an Apple M6 Mac mini with 24 GB RAM and macOS 27.0.1. The local limit was 60 seconds per pair, with a sampled 6 GiB RSS cap per binary. Wall time includes the actual tool invocation and, for the two adapters, the Choi check. It excludes preparation of the shared input, and peak MiB measures the maximum main worker RSS across the two sides. It excludes the Python checker and solver subprocess memory. Process creation and short-interval sampling affect sub-50 ms entries. Suite runs overlapped briefly. These timings characterize the measured pipelines and machine.

## Native specification interfaces

AutoQ CQ's native verification command takes one program and single-root sLSTA
preconditions and postconditions. It checks whether the symbolic execution
result is included in the postcondition with the same color sequence and an
amplitude scale shared across each matched quantum tree. This directly
constrains the accepted sets of classical stores and quantum states.

IRENE's native interface compares two observable channels with a specified
input/output correspondence. A preparation circuit or a reference program can
encode some pre/post obligations. The paper and the tested worker expose no
general interface for sLSTA language inclusion. HQbricks directly supports
pre/post-style verification using an input HPS and an output HPS equality,
refinement or probability assertion. Its assertion interface does not define
AutoQ's sLSTA set semantics or same-color inclusion. The coverage and timing
table above describes observable-channel checks and cannot establish how the
three tools compare on native pre/post verification.
[IRENE equivalence semantics](https://arxiv.org/html/2609.36065v1#S2.SS3) ·
[HQbricks assertion semantics](https://arxiv.org/html/2604.24578v1#S8.SS2)

## Reproduce

Follow the [AutoQ and external worker build instructions](../../benchmarks/CQ/README.md#reproducing-the-experiments).
From the repository root, run the channel experiment into a new directory.

```sh
python3 benchmarks/CQ/reproduce.py build/cq-channel --suite channel
```

The merged results are in `build/cq-channel/channel/results.csv`. Each suite
also contains individual worker logs and CSV files. The runner reads
`benchmarks/openqasm3-programs/manifest.toml` and
`benchmarks/qubit-reuse/manifest.toml` in the pinned IRENE snapshot. For
`benchmarks/caqr/manifest.toml` it selects IDs containing `bv-n10` or
`cc-n10`. A fresh run records both unbounded RUS entries as `out_of_scope`
for all tools. The archived IRENE results retain the two original parser
diagnostics. The loop-free comparison covers 37 pairs in both versions.

The full rerun of [the reproduction scripts](https://github.com/guluchen/AutoQ/commit/ad8cde5575056b2964c67cfb6bf6b8aa536597a9)
matched every archived EQ and NEQ verdict. AutoQ reached the 60 s timeout
on Qubit Reuse variants 0006, 0008, 0009 and 0010. The archived run reached
the 6 GiB worker cap on those four pairs. Both runs decided the same cases.

To inspect a single pair, run the same worker wrappers with a case filter.
The commands below check the missing phase correction and retain the
per-side inputs, logs and witness details.

```sh
base=outputs/irene-hqbricks-cq
rust=build/cq-tools/irene/target/release
hq=build/cq-tools/hqbricks/_build/default/example/autoq_hqbricks_worlds.exe
manifest=build/cq-tools/irene/benchmarks/openqasm3-programs/manifest.toml
case_id=openqasm3-teleportation-missing-phase-correction
python3 "$base/irene_run.py" "$rust/irene-experiment-worker" "$manifest" build/pair/irene --case "$case_id"
python3 "$base/compare.py" hqbricks "$hq" "$rust/autoq-irene-lower" "$manifest" build/pair/hqbricks --case "$case_id"
python3 "$base/compare.py" autoq build/cli/autoq-worlds "$rust/autoq-irene-lower" "$manifest" build/pair/autoq --case "$case_id"
python3 "$base/merge.py" build/pair/results.csv --suite hybrid-qasm \
  build/pair/irene/irene.csv build/pair/hqbricks/hqbricks.csv build/pair/autoq/autoq.csv
```

The two magic-state pairs return no HQbricks verdict because the exported trace was
`17/2`. A smoke test with `H q[0]; measure q[0] -> c[0]; if (c[0]) { H q[1]; }`
yielded trace `5/2` through this adapter even with HQbricks rewrites disabled.
The same circuit with the last conditional removed had trace one. The study records
the failing trace rather than inferring either EQ or NEQ from it.
