# Single-root sLSTA reduction

This batch covers all 218 original `.slsta` files in the workspace. It removes colors that cannot participate in a complete synchronized run, then merges states at the same level with identical labeled, color-indexed continuations. This is a bottom-up reduction of the existing color encoding.

All reduced files have one root and the same Constants and Constraints sections. AutoQ verified same-color inclusion in both directions between every original and reduced spec using an identity program. The originals remain in their existing locations. Reduction outputs are mirrored under `specs/`.

`results.csv` contains both file counts and the counts after loading into the executor. Reduction and validation times are recorded separately. Reproduce the batch from the workspace root with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 outputs/cq-lsta-minimization-20261217/run.py
```
