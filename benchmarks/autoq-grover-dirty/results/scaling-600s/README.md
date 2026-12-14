# AutoQ Grover scaling results

The sequential sweep used AutoQ SWTA with direct shifts, one entailment, and automatic qubit ordering. Each configuration selected every work wire as dirty. The run started at `Grover/04` and used a 600-second wall-clock cap and a sampled 12 GiB process-tree RSS cap per circuit.

| Case | Total qubits | Dirty targets | Wall seconds | Result |
|---|---:|---:|---:|---|
| Grover/13 | 25 | 11 | 17.720008 | SAFE |
| Grover/14 | 27 | 12 | 50.028607 | SAFE |
| Grover/15 | 29 | 13 | 148.914380 | SAFE |
| Grover/16 | 31 | 14 | 409.908279 | SAFE |
| Grover/17 | 33 | 15 | 600.028267 | Timeout in gate execution |

All cases from `Grover/04` through `Grover/16` returned SAFE. On `Grover/16`, gate execution took 409.500806 seconds and entailment took 0.546 ms. `Grover/17` reached the wall-clock cap before entailment. Its recorded wall time includes the process termination overhead. The sweep stopped there.

The archive contains one measurement per circuit. The commands in the JSONL use paths relative to the AutoQ repository. [PDF table](grover-dirty-scaling-600s.pdf) · [LaTeX source](grover-dirty-scaling-600s.tex) · [Measured attempts](attempts.jsonl) · [Run configuration](configuration.json)
