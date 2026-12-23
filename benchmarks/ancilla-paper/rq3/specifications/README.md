# RQ3 — Parameterized SWTA specifications

Each symbolic case describes all admitted widths, including the minimum width of its circuit family. The [specification index](index.json) links the exact precondition, projected postcondition, and execution-output automata for the clean, Z, and X obligations of all eleven configurations. The precondition is the fixture's `input.json`; the postcondition is its `projection.json`, which is compared with `output.json`.

All 99 input, projection, and output JSON files were checked byte-for-byte against the output of the yfclab2 experiment. They match the [checked-in symbolic fixtures](../../../popl2026-ancilla-safety/fixtures/manifest.json), including the original color mapping.

To regenerate an individual configuration from its WTTs, follow the setup in the [paper experiment README](../../README.md#rq3--run-the-parameterized-experiments) and select a case:

```bash
python -B benchmarks/popl2026-ancilla-safety/verify_with_limits.py \
  --case grover-direct-workspace --output-dir build/inspect-rq3 --timeout 600 --memory-gib 12
```
