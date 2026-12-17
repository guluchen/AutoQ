# CQ-LSTA smoke runs

The logs, `results.json`, and `automata-sizes.csv` describe the original runs. Specs that originally had multiple roots were archived as `.slsta.legacy`. The corresponding `.slsta` files now have one root and preserve the original configurations with colors reindexed. The earlier same-color verdicts and size measurements apply to the original inputs. See [the audit](../cq-lsta-single-root/audit.csv) for the changed files.

`single-root/LF-REP-n3/` contains a single-root translation of the LF-REP input and a single-root postcondition for its feasible syndromes and clean encoded target. The four input error patterns are selected by stem-root color masks 1, 2, 4, and 8. The corresponding syndrome bits are 00, 10, 11, and 01. The current executor retains zero-vector projections. Its inclusion check considers those projections as additional configurations, so the feasible-only postcondition is expected to fail for the recovery program. Use `identity.qasm` with `pre.slsta` as both pre and post for a positive check of the input language.

`single-root/LF-GHZ-n8-xor-forget/` verifies the quantum output using the XOR-based program, a final `forget;`, and an empty-stem, single-root postcondition.

`single-root/LF-REP-n3-decoder/` verifies the decoder on the four syndrome/error pairs after syndrome extraction and ancilla reset. It uses all five classical update instructions and `forget;`. Its `test.py` reruns the positive case and omits one use of each instruction to check that the example exercises it.
