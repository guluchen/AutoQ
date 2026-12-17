# Loop-free benchmarks with one-root specifications

This run covers the same 44 variants across ten benchmark families and two controls as the earlier smoke run. Each precondition and postcondition has exactly one root. Reproduce the results from the workspace root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 outputs/cq-lsta-paper-ops-20261217/run.py
```

The CSV reports one elapsed wall-clock measurement per AutoQ invocation, in seconds, including input loading, execution, and inclusion. The 60-second limit applies per invocation. File generation is outside the timer. State and transition counts describe the loaded precondition, loaded postcondition, and execution result directly before inclusion. Counts for the files before loading are included separately. The native W rotation probe stops before inclusion.

The programs use the paper instructions and usually project the stem with `forget;` before checking a quantum postcondition. REP runs the full syndrome extraction and Boolean decoder. REP, FLAG, and QFT allow zero projections using a symbolic scalar on the expected target ray. FLAG and QFT encode any deviation from the expected classical output in a clean witness qubit before projection. W keeps the parity bit in a witness qubit, and the single-root symbolic postcondition allows either exact parity/ray pair with mutually exclusive symbolic coefficients. The seeded W variant still excludes the unsupported arbitrary-angle initialization gate. CTRL-READOUT retains the outcome in a witness and checks its allowed basis support. The run does not measure output probabilities.

The earlier runtime results used different encodings and sometimes multiple roots, so they are unsuitable for a direct speedup comparison. Use the raw QASM and specifications under `runs/` to inspect each variant.
