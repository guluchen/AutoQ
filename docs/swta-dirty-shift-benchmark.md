# Direct SWTA dirty shift: benchmark

For `m` dirty qubits, the paper's `P` increments the register modulo `2^m`, and `P†` decrements it. The selector wrapper applies both only on branch `10`. In [the gate decomposition](../src/ancilla.cc#L184), AutoQ applies a cascade of controlled X gates for `P` and reverses it for `P†`.

The [direct SWTA transformer](../src/weighted.cc#L595) adapts the paper's LSTA carry construction. It reuses unchanged subtrees for carry or borrow zero and memoizes one transformed copy per reached state for carry or borrow one. At a dirty level, it swaps each color's two branches, keeping the weight with its successor. The branch's input bit determines whether the carry or borrow continues. Normalizing the rewritten subtrees preserves exact amplitudes and sharing; the color sequence is unchanged. The reflection and inclusion algorithm were not modified.

## Results

Times are median AutoQ elapsed milliseconds, including load, setup, gate execution, and inclusion, but not process startup and CLI parsing. Operation counts include the entire verification circuit and count each native shift as one operation.

| Workload | Dirty qubits | Verdict | Decomposed → direct operations | Direct (ms) | Decomposed, same order (ms) | Original AutoQ (ms) | Same-order speedup |
|---|---:|---|---:|---:|---:|---:|---:|
| Identity | 1 | Pass | 24 → 20 | 0.426 | 0.464 | 0.438 | 1.09× |
| Identity | 8 | Pass | 330 → 102 | 1.315 | 2.898 | 3.684 | 2.20× |
| Identity | 16 | Pass | 1162 → 198 | 3.453 | 20.097 | 26.665 | 5.82× |
| Identity | 32 | Pass | 4362 → 390 | 14.837 | 215.561 | 264.242 | 14.53× |
| Identity | 48 | Pass | 9610 → 582 | 41.681 | 919.128 | 1092.009 | 22.05× |
| Borrowed MCX | 1 | Pass | 33 → 29 | 0.613 | 0.714 | 0.832 | 1.16× |
| Borrowed MCX | 4 | Pass | 127 → 75 | 1.687 | 2.128 | 5.569 | 1.26× |
| Borrowed MCX | 8 | Pass | 367 → 139 | 9.821 | 26.806 | 159.607 | 2.73× |
| Borrowed MCX | 12 | Pass | 735 → 203 | 19.365 | 109.540 | 240.010 | 5.66× |
| Borrowed MCX | 16 | Pass | 1231 → 267 | 34.090 | 430.462 | 2568.061 | 12.63× |
| Phase leak | 1 | Fail | 34 → 30 | 0.636 | 0.701 | 0.852 | 1.10× |
| Phase leak | 4 | Fail | 128 → 76 | 1.717 | 2.234 | 5.649 | 1.30× |
| Phase leak | 8 | Fail | 368 → 140 | 9.882 | 27.179 | 157.363 | 2.75× |
| Phase leak | 12 | Fail | 736 → 204 | 19.432 | 110.679 | 246.401 | 5.70× |
| Phase leak | 16 | Fail | 1232 → 268 | 34.622 | 435.549 | 2619.322 | 12.58× |

All three variants agreed on all 15 verdicts. The direct and same-order decomposed variants also had identical final SWTA state and transition counts in every case. Comparing to the original executable includes the effect of the new order, whereas the same-order column isolates the shift implementation. For the 48-dirty-qubit identity, median whole-process wall time was 46.5 ms direct, 927.7 ms decomposed on the same order, and 1099.7 ms on the original executable.

## Reproduce

[The benchmark driver](../tools/benchmark_dirty_shift.py) generates an identity (wrapper cost only), a mixed clean/dirty circuit that implements a multi-controlled X using borrowed wires, and the same circuit with a Z on the least significant dirty bit. The Z changes relative phase without flipping the dirty basis bit, so the unsafe case specifically exercises the shift comparison. The driver checks verdicts and verifies identical qubit mappings for the two matched variants.

The table uses one warmup and seven timed runs per case and variant, rotating variant order. Both binaries were Release builds (`-O3 -DNDEBUG`, GCC 16.2.1); runs shared one logical CPU on an Intel Core i7-1165G7. The original binary was built from `f3c6452ca`, before this change. From the AutoQ repository root:

```sh
python3 tools/benchmark_dirty_shift.py --autoq build/cli/autoq \
  --original path/to/pre-optimization/autoq --runs 7 > dirty-shift.csv
```

Omit `--original` to compare only the two implementations on the same layout. CSV output includes gate-execution, inclusion, and whole-process wall times separately.
