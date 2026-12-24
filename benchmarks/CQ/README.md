# Classical–quantum benchmarks

Each case in this directory has `pre.slsta`, `program.qasm`, and
`post.slsta`. Both sLSTAs declare exactly one root. The programs are loop-free
and run through AutoQ's same-color inclusion mode. For concrete CQ Hoare
verification, a synchronized execution run whose entire quantum vector is zero
is ignored: it represents an impossible measurement outcome, even if its
classical store or choice word has no matching postcondition run. Nonzero
vectors must still match the store, choice sequence and a common nonzero
amplitude scale. Literal same-color automata inclusion and symbolic verification
retain their existing semantics.

[Case index](cases.json) lists the directory and expected verifier verdict for
each variant. `OK` means the output satisfies the postcondition, `failed`
means inclusion rejects it, and `error` identifies an intentional diagnostic.

| Group | Cases | Coverage |
| --- | ---: | --- |
| `suite` | 44 | LF-BOOL, LF-FLAG, LF-GHZ, LF-INJECT, LF-LRCX, LF-MBQC, LF-QFT, LF-REP, LF-SWAP, LF-W, CTRL-READOUT, and CTRL-UNITARY |
| `factored` | 11 | Compact LF-REP specifications for odd data-qubit counts from 3 through 13, including threshold mutants |
| `scaling` | 10 | LF-GHZ and LF-REP size sweeps. The largest instances can exceed a 60-second run budget. |
| `examples` | 10 | Small examples of measurement, branching, classical operations, `forget`, and color-sensitive rejection |

Run a case from the repository root.

```sh
case_dir=benchmarks/CQ/LF-REP/factored-n13-good
./build/cli/autoq ver --slsta-sizes \
  "$case_dir/pre.slsta" "$case_dir/program.qasm" "$case_dir/post.slsta"
```

The factored REP cases encode an allowed set of data-qubit bit flips through
per-level colors and a bound on Hamming weight. The [case index](cases.json)
also records the expected rejection of the intentionally incorrect decoders.
The scale cases and the nested-feedback REP example keep the original
correction circuits and end with `forget;`. Their postconditions check the
target quantum state using the input's quantum colors. The nested REP
postconditions also accept zero projections.

## Reproducing the experiments

Run the commands below from the AutoQ repository root on macOS or Linux.
The runners use Python 3.11 or newer and its standard library. A fresh run
requires a new output directory. The archived CSVs stay in the repository,
and the scripts write measurements, generated inputs and logs under the
directory you supply.

| Experiment | Inputs | Verification | Archived measurements |
| --- | --- | --- | --- |
| Local CQ | [75 cases](cases.json) | AutoQ pre/post, HQbricks assertions and IRENE reference-program comparisons where supported | [CSV](PrePostComparison/family-results.csv) |
| Adapted examples | [35 cases](PrePostComparison/cases) | AutoQ pre/post and HQbricks assertions or probability-one checks | [CSV](PrePostComparison/paper-results.csv) |
| Observable channels | 37 loop-free pairs from the IRENE manifests | IRENE equivalence and exact Choi comparisons of AutoQ and HQbricks outputs | [CSV](../../outputs/irene-hqbricks-cq/results.csv) |

See the [native specifications and translations](PrePostComparison/README.md)
and [per-case results](PrePostComparison/RESULTS.md) for the obligations and
the [channel study](../../outputs/irene-hqbricks-cq/README.md) for input/output
correspondences. The native and channel studies answer different questions.
For instance, same-color inclusion permits one common nonzero scale per
matched quantum tree. The channel check also compares probabilities.

### 1. Build AutoQ

Use a C++20 compiler, CMake, Boost 1.71–1.89 and the ANTLR4 C++ runtime.
See the [dependency script](../../install-dependencies.sh). Use the default
FiveTuple backend and Release mode. On Homebrew with Boost 1.85, pass
`-DBoost_DIR="$(brew --prefix boost@1.85)/lib/cmake/Boost-1.85.0"` to CMake
if the default Boost installation is outside the supported range.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j 4
cmake --build build --target autoq-worlds -j 4
ctest --test-dir build --output-on-failure
```

The optional `autoq-worlds` target exports amplitudes and classical histories
for the channel study. For AutoQ alone, the 110 checked-in specifications
and the normal `autoq` executable suffice.

```sh
python3 benchmarks/CQ/reproduce.py build/cq-autoq --suite autoq
```

### 2. Build the external workers

Install Git, tar, patch, Rust 1.91 or newer with Cargo, a C/C++ toolchain,
make, m4, opam, pkg-config, GMP and MPFR 4.2 or newer. Put Bitwuzla and
cvc5 on PATH. The original runs used Bitwuzla 0.11.1, cvc5 1.5.0 and Rust
1.97.1. IRENE also supports Z3 for its solver portfolio. Record the solver
versions and availability when comparing results.

In a new opam switch, install the OCaml libraries used by the HQbricks
workers. These commands assume opam has already been initialized.

```sh
opam switch create cq-ocaml 5.3.0
eval "$(opam env --switch=cq-ocaml)"
opam install -y dune.3.25.0 dune-configurator.3.25.0 zarith.1.14 \
  ppx_deriving.6.2.0 ppx_deriving_yojson.3.10.0 yojson.3.0.0
opam install -y mlmpfr.4.2.1
```

On the original Mac, mlmpfr 4.2.1 required the following workaround for
OCaml 5.3.0. If the mlmpfr build fails on OCaml internal declarations,
install the patched source in the same switch.

```sh
opam source mlmpfr.4.2.1 --dir build/mlmpfr
python3 -c 'from pathlib import Path; p=Path("build/mlmpfr/src/mlmpfr_stubs.c"); p.write_text("#define CAML_INTERNALS\n"+p.read_text())'
opam pin add -y mlmpfr.4.2.1 ./build/mlmpfr
```

The [setup script](prepare_tools.py) extracts pinned source snapshots,
installs the local adapters in those snapshots, applies the
[HQbricks printer patch](../../outputs/irene-hqbricks-cq/hqbricks-ppx-compat.patch)
and builds the workers. It uses the IRENE worker's Cargo lockfile.

- [IRENE](https://github.com/WindOctober/Irene/tree/4d5eec98331ef63188316bffa3b7554a0bd8c619) at `4d5eec98331ef63188316bffa3b7554a0bd8c619`
- [HQbricks](https://github.com/Qbricks/hqbricks/tree/91bd1bd0225eeb4c76c73b09b948f8eb00c71cce) at `91bd1bd0225eeb4c76c73b09b948f8eb00c71cce`

```sh
python3 benchmarks/CQ/prepare_tools.py build/cq-tools
```

For local repositories, add `--irene-source /path/to/Irene --hq-source /path/to/hqbricks`.
Each repository must contain the pinned commit. Only committed files enter
the snapshots. With cached dependencies, Cargo can run with `CARGO_NET_OFFLINE=true`.
To use another worker directory, pass `--tools PATH` to the runner.

### 3. Run and inspect results

```sh
python3 benchmarks/CQ/reproduce.py build/cq-smoke --suite smoke
python3 benchmarks/CQ/reproduce.py build/cq-run
```

The smoke test checks teleportation and a missing phase correction, GHZ-8
and a missing X correction, and both teleportation channel pairs. Use
`--suite native` or `--suite channel` to run one study. The full run takes
several minutes when large cases reach their limits. For timing measurements,
run the studies on an idle machine and record the hardware and OS.

- `native/family-results.csv` and `native/paper-results.csv` contain the
  merged data. `native/RESULTS.md` lists the property, verdict and time for
  each case. The separate guided HQbricks runs use checked rewrite hints.
  The generated reference and candidate programs are in `native/local/`.
- `channel/results.csv` joins the three tools by manifest ID. The suite
  directories retain their logs and intermediate files. Two unbounded RUS
  entries are recorded as `out_of_scope` and skipped by all three runners.
  The archived IRENE CSV records the original worker's unsupported-while
  diagnostics for those two entries. Both denominators use 37 bounded pairs.
- A native `failed` is a rejected inclusion. A HQbricks `no-proof` means
  the selected rules did not prove the assertion. IRENE `eq` and `neq` are
  judgments about the specified observable outputs. A timeout, memory limit,
  unsupported operation or inconclusive result supplies no proof.

The runners check completed verdicts against the expected properties and
manifest labels. They retain resource limits and unsupported cases. The two
intentional AutoQ diagnostics must match the expected error messages. A
fresh run can differ in timing, resource limits, or the number of conclusive
results. The archived data were collected on an Apple M6 Mac mini with
24 GB RAM running macOS 27.0.1, with some runs overlapping in time.

Each native worker invocation has a 60 s wall limit and a 6 GiB main-process
RSS threshold sampled every 5 ms. The native runner takes medians of three
samples for local cases and five for adapted examples. It stops after an
error, a resource limit or a sample longer than two seconds. For external
inputs checked individually, times are summed and peak RSS is the maximum.
The channel study uses one run per pair with a shared 60 s budget for both
sides and the exact comparison. RSS excludes solver subprocesses and the
Python checker. AutoQ core time adds execution, graph preparation and
inclusion. Gate and measurement times are subsets of execution.

### 4. Regenerate inputs and paper figures

To reconstruct the 35 adapted cases using IRENE's pinned manifests, run
the generator into a separate directory and compare with the checked-in
files. The native runner uses the checked-in cases by default.

```sh
irene=build/cq-tools/irene
python3 benchmarks/CQ/PrePostComparison/generate.py "$irene" \
  "$irene/target/release/autoq-irene-lower" --output build/cq-fixtures
diff -qr benchmarks/CQ/PrePostComparison/cases build/cq-fixtures
```

With NumPy and Matplotlib installed, generate the coverage and LF-REP
tables, the per-case LaTeX appendix and the two vector figures. The first
command uses the archived measurements. The second uses the new run.

```sh
python3 benchmarks/CQ/paper_tables.py build/cq-tables
python3 benchmarks/CQ/paper_tables.py build/cq-new-tables --input build/cq-run/native
```

## LF-REP at 13 data qubits

Both builds verified the same 26-qubit program with the same single-root
specifications. Time and peak resident memory are medians over three runs on
the same machine. State and transition counts include the classical stem when
it is present.

| Measurement | Reduce only before inclusion | Reduce during execution |
| --- | ---: | ---: |
| Wall time | 7.62 s | 9.73 s |
| Peak resident memory | 893 MiB | 213 MiB |
| After the last measurement | 798,976 / 1,217,690 | 188,313 / 216,799 |
| Immediately before `forget` | 798,976 / 1,217,690 | 200,231 / 240,537 |
| After execution | 639,232 / 1,057,946 | 40,487 / 80,793 |
| Before inclusion | 40,487 / 80,793 | 40,487 / 80,793 |

Each graph size is states / transitions. The measurement and `forget`
checkpoints were measured with truncated copies of the program.

To repeat this comparison, use a full Git clone containing commit
`46e760c0f44dd21e2fd8d3c0fa4338400e5dd17f`. The [script](reduction.py)
extracts that revision, applies the [late reduction patch](late-reduction.patch)
and compiles a separate Release executable. The patch reduces across the
forest roots immediately before inclusion and reports both graph sizes.
Use `--cmake-arg=-DBoost_DIR=PATH` if the baseline requires a custom Boost path.

```sh
python3 benchmarks/CQ/reduction.py build/cq-reduction
```

The full program must verify on both builds. The two truncated programs
still have a classical stem. They report their graph size and then produce
the expected dimension diagnostic against the stem-free postcondition.
`reduction.csv` records the graph sizes and the median wall time and RSS
of three runs. The last two checkpoints share the same full-program runs.
The separate `late/` and `shared/` directories contain the raw logs.

Archived measurements and generation details are available for the
[44-case suite](../../outputs/cq-lsta-paper-ops-20261217/README.md),
[compact LF-REP](../../outputs/cq-lsta-factored-20261217/README.md), and
[scaling runs](../../outputs/cq-lsta-scale-20261217/README.md).
