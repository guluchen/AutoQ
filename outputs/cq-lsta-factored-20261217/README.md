# Factored LF-REP input specifications

This variant runs the same paper-ops decoder with a single-root, weight-bounded sLSTA input. The input uses the `AutoQ::ConcreteAutomata::basis(n)` construction as a model. Each data-qubit level selects an error bit with color mask 1 or 2. Both nonzero logical branches read the same bit, and the zero-amplitude suffixes share states. Live states remember the running weight and the logical branch. Classical stem labels, the reference and clean syndrome ancillas retain their original meaning.

The quantum postcondition accepts both data-layer colors for the expected ray. The scalar parameter allows the zero projections retained by the executor. The number of roots remains one, and the program checks the same-color postcondition with the new encoding. Compared with the enumerated input, the color word has a different layout. The program compares against the freshly paired postcondition.

The generator checks the exact set of classical labels and amplitude trees with colors erased against an independent enumeration of errors of weight at most `floor((n-1)/2)`. For n=3 and n=5 it also checks against the earlier benchmark files. It checks that the postcondition's amplitude trees are unchanged by the mask expansion.

`results.csv` reports sizes and one wall-clock measurement per program invocation. Files under `runs/` contain the exact specifications, QASM and raw logs. To rerun from the workspace root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 outputs/cq-lsta-factored-20261217/run.py 3 5 7 9
```

To find the 60-second limit for the valid decoder, run successive odd numbers of data qubits and stop at the first resource limit:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 outputs/cq-lsta-factored-20261217/run.py --positive-only --stop-on-limit 11 13 15 17
```

The runner limits each AutoQ invocation to 60 seconds of wall-clock time and 10 GiB of resident memory. Input generation and the exact-language check are timed separately. The pre and post counts are for the loaded sLSTAs. The historical CSV contains the measurements before quantum suffix sharing was introduced. In newer runs, the raw log records the output after executing the program under `after_execution` and the graph sent to the inclusion check under `before_inclusion`.

The [CQ benchmark catalogue](../../benchmarks/CQ/README.md) has the organized
cases and the comparison between reduction during execution and reduction only
before inclusion at n=13.
