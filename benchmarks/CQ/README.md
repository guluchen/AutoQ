# Classical–quantum benchmarks

Each case in this directory has `pre.slsta`, `program.qasm`, and
`post.slsta`. Both sLSTAs declare exactly one root. The programs are loop-free
and run through AutoQ's same-color inclusion mode.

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

Archived measurements and generation details are available for the
[44-case suite](../../outputs/cq-lsta-paper-ops-20261217/README.md),
[compact LF-REP](../../outputs/cq-lsta-factored-20261217/README.md), and
[scaling runs](../../outputs/cq-lsta-scale-20261217/README.md).
