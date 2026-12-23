# AutoQ clean and dirty ancilla verification

This branch extends AutoQ with direct clean and dirty ancilla checks, synchronized weighted tree automata (SWTAs), and same-color entailment. Existing `.lsta` specifications can use wildcard postcondition amplitudes and the weighted backend where eligible. [Upstream AutoQ](https://github.com/fmlab-iis/AutoQ)

## Check ancillas directly

```bash
./build/cli/autoq ancilla demo/ancilla-q1/circuit.qasm --clean 1
./build/cli/autoq ancilla unit_tests/testcase/AncillaCli/mixed.qasm --clean 'clean[0]' --dirty 'work[0],work[1]'
```

List each ancilla once. Numeric indices start at zero and count across quantum registers in declaration order. Register references use local indices and should be quoted in the shell. Unlisted qubits are arbitrary inputs. The command accepts unitary OpenQASM 2.0 or 3.0 circuits in AutoQ's supported syntax, including finite `for` loops. [Supported OpenQASM syntax](./docs/qasm_description.md)

AutoQ builds the specifications in memory. A clean qubit starts in `|0⟩` and must return to `|0⟩` for all data and dirty inputs. Dirty qubits must be restored even when their inputs are entangled with the other wires. The operation on the other wires must be independent of the dirty inputs. AutoQ includes all computational-basis assignments of the unfixed inputs, and linearity extends the checks to arbitrary states.

`--dirty-method single` is the default. For dirty or mixed assignments, it uses two selector qubits to combine the checks in one entailment. The controlled gates borrow available wires and restore them, adding temporary wires if needed. Pass `--dirty-method 2m` to run two checks for each of the `m` dirty targets in the same process. Each target must restore `|0⟩` and `|+⟩`, with other dirty targets arbitrary and any declared clean targets still fixed to `|0⟩`. The combined verdict requires every check to pass.

`--dirty-method two` checks the whole dirty register with two entailments. The first uses one input color per computational-basis bit and requires each dirty output bit to match its input color. The second fixes all dirty inputs to zero and places Hadamards on all dirty wires before and after the circuit. The dirty register must return to zero, which checks preservation of its uniform superposition. Clean targets remain fixed to zero in both checks. This method uses no additional verification qubits. Its statistics identify the two checks as `Z-all` and `X-all`.

`--dirty-method two-selector` combines those two register-wide checks into one entailment with one extra selector qubit. Selector zero uses the computational-basis check; selector one uses controlled Hadamards before and after the original circuit to check uniform-superposition restoration. The precondition and postcondition use matching selector colors. Its statistics identify the combined check as `Z-X-selector`.

```bash
./build/cli/autoq ancilla unit_tests/testcase/AncillaCli/identity.qasm --dirty 0,1 --dirty-method 2m --stats-json
```

The default backend is SWTA with same-color inclusion. For a single-entailment dirty check, SWTA applies the selector-controlled cyclic shift and its inverse directly to the weighted automaton. It visits the selector levels first and the dirty levels from least to most significant (the `--dirty` list still gives the register MSB first). The reflection still uses borrowed wires. Use `--decompose-dirty-shift` to run the original gate-by-gate shift on the same qubit order as the direct version. `--no-reorder` retains the declared qubit order and uses the decomposition; `--lsta` also uses the decomposition, with same-color LSTA inclusion. For custom specifications, use `autoq ver pre.lsta circuit.qasm post.lsta`.

With `--stats-json`, `BENCH_PHASE` records indicate load, setup, gate execution, and inclusion. `BENCH_LEG` records report each completed check's verdict, setup time, gate execution time, inclusion time, elapsed time from command start, and initial and final automaton sizes. All times are in seconds. The phase records can identify where a run interrupted by a timeout stopped. Qubit and gate counts describe the executed verification circuit, including its wrapper when applicable. Each direct shift counts as one operation.

## Classify a whole register

```bash
./build/cli/autoq ancilla unit_tests/testcase/AncillaCli/classify.qasm --classify-register anc --stats-json
```

This command classifies each wire in the named QASM register independently, allowing arbitrary inputs on all other wires. AutoQ adds one Bell-pair reference per selected wire and executes the original circuit once. It then uses the shared SWTA for the joint dirty test and any additional per-wire entailments.

- `dirty-safe` means the wire can be borrowed in an arbitrary state and is also clean-safe.
- `clean-only` means the wire is restored when initialized to `|0⟩` and fails the dirty check.
- `neither` means the wire fails both checks.

The example has one wire in each category. `--stats-json` adds `ANCILLA_CLASS` records per wire and an `ANCILLA_SUMMARY` record with the three counts. Use `--classify-register` with SWTA on its own, without `--clean`, `--dirty`, `--dirty-method`, or `--lsta`.

## Ancilla safety benchmarks

The [ancilla-safety paper evaluation](./benchmarks/ancilla-paper/README.md) organizes the complete RQ1–RQ3 benchmarks, published measurements and instructions for reproducing fresh results. RQ1 covers 57 single-target circuits, RQ2 covers 51 full-register circuits, and RQ3 covers eleven parameterized configurations. The fixed-width runner supports serial or Linux physical-core parallel execution.

The CAV 2026 source suite also includes the original 57 circuits, nine supported-gate variants, and 21 preliminary multi-target configurations for MCX, Adder, and Grover. The reproduction script reruns AutoQ, QCEC, and Quokka# and generates LaTeX tables from the new timings. Use `--multi-target-only` to regenerate the preliminary multi-target report. [Setup and multi-target command](./benchmarks/cav2026-ancilla-safety/README.md#reproduce-only-the-multi-target-table) · [Benchmark manifest](./benchmarks/cav2026-ancilla-safety/manifest.json)

The [parameterized ancilla safety suite](./benchmarks/popl2026-ancilla-safety/README.md) reuses the POPL 2026 circuit WTTs and checks all admissible sizes using AutoQ's general SWTA invariant checker. It supplies clean, computational-basis, and uniform-superposition specifications and exports the symbolic automata and color mappings in JSON.

### Reproduce the AutoQ Grover comparison

After building AutoQ and setting up the comparison tools, run this from the repository root. The runner checks every work wire as dirty, defaults to `Grover/04` through `Grover/17`, and gives each method 600 seconds per circuit. [Tool setup and run options](./benchmarks/cav2026-ancilla-safety/README.md#compare-tools-on-the-autoq-grover-series)

```bash
python3 -B benchmarks/cav2026-ancilla-safety/reproduce_tables.py \
  --autoq-grover \
  --output-dir build/autoq-grover-comparison \
  --pdf
```

The PDF is written to `build/autoq-grover-comparison/multi-target-ancilla-table.pdf`. Use `--autoq-grover 13:17` to compare only those larger sizes. The benchmark directory contains the original and repaired QASM through `Grover/21` and a separate AutoQ-only runner that stops at the first resource limit. [AutoQ Grover scaling suite](./benchmarks/autoq-grover-dirty/README.md) · [600-second sweep results](./benchmarks/autoq-grover-dirty/results/scaling-600s/README.md)

## Clean ancilla demos

Each example checks that a clean ancilla returns to `|0⟩` after a three-qubit circuit. The precondition fixes the ancilla to zero and includes all four computational basis inputs of the two data qubits. Linearity extends the restoration check to arbitrary data superpositions.

- [First qubit](./demo/ancilla-q0) uses ancilla `q[0]` at LSTA level 1.
- [Middle qubit](./demo/ancilla-q1) uses ancilla `q[1]` at LSTA level 2.
- [Last qubit](./demo/ancilla-q2) uses ancilla `q[2]` at LSTA level 3.

`circuit.qasm` restores the ancilla with a final CNOT. `leak.qasm` omits that gate and leaves nonzero amplitude on an ancilla-`1` branch. The [demo guide](./demo/README.md) lists the amplitude patterns and explains both outcomes.

## Build and run

On Ubuntu, Debian, macOS, or WSL2, install the dependencies and build AutoQ from the repository root.

```bash
./install-dependencies.sh
make
make test
```

Run the two variants of the middle-qubit example from the repository root. The commands print `[OK]` and `[failed]`, respectively.

```bash
case_dir=demo/ancilla-q1
./build/cli/autoq ver "$case_dir/pre.lsta" "$case_dir/circuit.qasm" "$case_dir/post.lsta"
./build/cli/autoq ver "$case_dir/pre.lsta" "$case_dir/leak.qasm" "$case_dir/post.lsta"
```

## Wildcards and color sequences

In a transition label `[symbol,C]`, `C` is a bitmask written as a decimal integer. Masks `1` (`0b01`) and `2` (`0b10`) each allow one choice. Mask `3` (`0b11`) allows either choice. Write `3` in the `.lsta` file. The literal `11` would be read as decimal eleven (`0b1011`).

At each level, the verifier takes the bitwise AND of the masks of the transitions used at that level. For example, `3 & 1 = 1`, so those two masks can synchronize on the choice with mask `1`. Masks `1` and `2` share no bit, so they cannot synchronize.

- `[*,C] -> q` matches any complex amplitude, including zero. Each leaf matches independently, even when multiple leaves use the same LSTA state.
- `[0,C] -> q` requires an exact zero amplitude. The demos put this condition on every leaf where the clean ancilla bit is `1`.
- SWTA and `--lsta --color-inclusion` require each accepting output run and each color sequence it admits to have a matching postcondition run using the same color at every level. Wildcard transitions still take part in color synchronization.

## Finite weighted verification

`autoq ver` uses SWTA by default for unitary circuits with concrete, finite-depth specifications that are deterministic for each color. It supports finite unrolled `for` loops. AutoQ uses LSTA for symbolic specifications, measurements, measured control flow, `--loopsum`, `--pack-colors`, and circuits that use `PRINT_AUT` or `PRINT_LANG`. Use `--swta` to require SWTA or `--lsta` to select the original backend. The LSTA backend uses independent-color inclusion unless you pass `--color-inclusion`.

AutoQ translates compatible `.lsta` inputs on the automata graph. It keeps the roots, levels, color masks, and successors in the input graph, with unit weights on internal edges and numeric amplitudes at the leaves. The SWTA may then share equal normalized subtrees during execution. Postcondition wildcards retain their declared color masks.

### Export SWTA specifications

Use `--dump-swta DIR` with `autoq ancilla` or `autoq ver` to export the exact
precondition and postcondition specifications of each entailment after any
qubit reordering, before execution. This also includes selector wires introduced
by the chosen ancilla verification method.

```bash
build/cli/autoq ancilla demo/ancilla-q1/circuit.qasm --clean 1 --dump-swta build/clean-specs
build/cli/autoq ancilla demo/ancilla-q1/circuit.qasm --dirty 1 --dirty-method two --dump-swta build/dirty-specs
```

Each entailment writes `check-1/pre.swta.json`, `check-1/post.swta.json`, and
`check-1/check.json` (then `check-2`, etc.). Use a separate output directory for
each run. In `check.json`, `wire_to_level` maps original and wrapper wire indices
to zero-based automaton levels, with an empty mapping denoting the identity.
The export is available for the concrete SWTA backend.

For `autoq ancilla`, add `--dump-swta-only` to generate all the specifications
without circuit execution or entailment. This also produces the obligations
that would otherwise have followed a timed-out check. For a large `2m` check,
add `--compact-2m` to represent its product specifications losslessly in one
`product-swta.jsonl` file. The [paper export guide](benchmarks/ancilla-paper/README.md#inspect-the-fixed-width-specifications)
shows how to generate and materialize individual pre/post SWTA pairs from a
benchmark case ID.

The `autoq-bounded-swta-v1` JSON format records a fixed-width SWTA's state count,
unit-weight root states, qubit count, and transitions. State IDs are zero-based;
`level` is one-based, with `qubits + 1` denoting colored leaf transitions.
`color_mask` is the original bit mask as a decimal string, so even 64-bit masks
can be read exactly. Internal branches list `[successor, weight]` pairs. Numeric
leaf coefficients are arrays of four exact rational strings in the basis
`1, z, z², z³`, where `z = exp(iπ/4)`. A postcondition wildcard leaf has the
literal string `"*"` and retains its color mask. For example:

```json
{
  "format": "autoq-bounded-swta-v1", "qubits": 1, "states": 2, "roots": [0],
  "transitions": [
    {"state": 0, "level": 1, "color_mask": "3", "left": [[1, 1]], "right": [[1, 1]]},
    {"state": 1, "level": 2, "color_mask": "1", "leaf": ["1/1", "0/1", "0/1", "0/1"]},
    {"state": 1, "level": 2, "color_mask": "2", "leaf": "*"}
  ]
}
```

This format retains colored wildcard leaves in a postcondition. The general
functional SWTA JSON format described below represents concrete weighted
functions without wildcard leaves.

HSL specifications describe sets of states and their internal colors are generated independently. AutoQ keeps independent-color inclusion for HSL pairs with differing color sequences, multiple color sequences, or a zero input state. Use `--color-inclusion` or `--swta` to request same-color matching explicitly.

The backend normalizes weighted subtrees after each gate and shares equal normalized states. It tests numeric postcondition leaves up to one common nonzero scale per color word. Use `--swta-exact` to require exact amplitudes. A `*` postcondition leaf accepts any amplitude while still requiring the matching color. Place `PRINT_STATS;` in the circuit to inspect weighted states and transitions at selected checkpoints.

For a single-root postcondition, the bounded inclusion checker checks support along one basis path and checks the common scale along two basis paths driven by the same color word. The native checker uses the finite layered graph of an eligible input. Multiple postcondition roots use a per-word check so that different roots can cover different words.

The default SWTA inclusion check uses bounded Karr for single-root postconditions and the existing color-matching procedure for multiple roots. Use `--swta-inclusion product` or `--swta-inclusion karr` to force a single-root algorithm. Use `--swta-inclusion automatic` for the constant-scale shortcut with Product fallback. Karr propagates a basis of reachable amplitude vectors. With `--swta-exact` it tests the amplitude difference, and in scaled mode it tests the difference of the cross products from two synchronized paths.

### General SWTA functional inclusion

The standalone Python prototype implements the domain comparison and sparse
zero-invariant procedure from [POPL 2026, §5.3](https://arxiv.org/pdf/2511.19897#page=16).
It accepts cyclic SWTAs and linear forms with multiple successors. It uses exact
coefficients in `Q(z)`, where `z = exp(iπ/4)`.

```bash
python3 tools/swta_inclusion.py left.json right.json
python3 tools/swta_inclusion.py --equivalence left.json right.json
```

An input lists a positive state count, a root, accepting leaf-state indices,
and transitions. State indices start at zero. Each successor pair lists the
state followed by its coefficient. Coefficients can be integers, exact rational
strings, or four such values in the basis `1, z, z², z³`. Explicit zero
coefficients keep their successors in the structural domain.

```json
{
  "states": 2,
  "root": 0,
  "leaves": [1],
  "transitions": [
    {"state": 0, "symbol": "a", "color": 1, "left": [[1, "1/2"]], "right": [[1, 1]]}
  ]
}
```

Use `--paper-export` for the sparse interchange from the AutoQ-Para benchmark
harness. The default dispatcher uses the bounded checker for fixed-depth
layered inputs with one successor per branch. Otherwise, it uses a topological
pass when the relevant structural frontier graph is acyclic and a worklist
when that graph has cycles. The tool reports the selected strategy and separate
domain and invariant timings. Use `--general` to bypass the bounded checker.

### Automatic qubit ordering for ancilla checks

AutoQ automatically selects a qubit order for eligible straight-line ancilla checks.
It compares breadth-first orders of the interaction graph against the input order
by summing the spans of multi-qubit gates. It applies the selected permutation to
the gate operands and both specifications in memory, carrying each wire's color
masks with it.

Automatic ordering works with both SWTA and LSTA verification. It
accepts product preconditions over computational-basis inputs and wildcard
postconditions with selected output bits fixed, such as the demo specifications
and the selector-wire specifications used by single-entailment dirty-ancilla checks.
Use `--no-reorder` to keep the input order or `--reorder` to require reordering
support and report an error for ineligible inputs.

See the [LSTA format](./docs/lsta_description.md), the [HSL format](./docs/hsl_description.md), and the [supported OpenQASM syntax](./docs/qasm_description.md). Run `./build/cli/autoq --help` for the available commands or `./build/cli/autoq ver --help` for verification options.

## Citation
Please cite the following papers if you use this tool for your research.

* <summary>
  <a href="https://dl.acm.org/doi/10.1145/3704868">P. A. Abdulla, Y.-G. Chen, Y.-F. Chen, L. Holík, O. Lengál, J.-A. Lin, F.-Y. Lo, and W.-L. Tsai, “Verifying Quantum Circuits with Level-Synchronized Tree Automata,” in <em>Proceedings of the ACM on Programming Languages 9 (POPL)</em>, 2025, pp. 923–953.</a>
</summary>

```bibtex
@article{10.1145/3704868,
  title = {Verifying Quantum Circuits with Level-Synchronized Tree Automata},
  author = {Abdulla, Parosh Aziz and Chen, Yo-Ga and Chen, Yu-Fang and Hol\'{\i}k, Luk\'{a}\v{s} and Leng\'{a}l, Ond\v{r}ej and Lin, Jyun-Ao and Lo, Fang-Yi and Tsai, Wei-Lun},
  journal = {Proceedings of the ACM on Programming Languages},
  volume = {9},
  number = {POPL},
  year = {2025},
  pages = {923--953},
  doi = {10.1145/3704868}
}
```

* <summary>
  <a href="https://link.springer.com/chapter/10.1007/978-3-031-90660-2_5">Y.-F. Chen, K.-M. Chung, M.-H. Hsieh, W.-J. Huang, O. Lengál, J.-A. Lin, and W.-L. Tsai, “AutoQ 2.0: From Verification of Quantum Circuits to Verification of Quantum Programs,” in <em>International Conference on Tools and Algorithms for the Construction and Analysis of Systems (TACAS)</em>, 2025, pp. 87–108</a>
</summary>

```bibtex
@InProceedings{10.1007/978-3-031-90660-2_5,
  author = {Chen, Yu-Fang and Chung, Kai-Min and Hsieh, Min-Hsiu and Huang, Wei-Jia and Leng{\'a}l, Ond{\v{r}}ej and Lin, Jyun-Ao and Tsai, Wei-Lun},
  booktitle = {International Conference on Tools and Algorithms for the Construction and Analysis of Systems (TACAS)},
  title = {AutoQ 2.0: From Verification of Quantum Circuits to Verification of Quantum Programs},
  year = {2025},
  pages = {87--108},
  doi = {10.1007/978-3-031-90660-2_5}
}
```

## License

AutoQ is released under the [MIT License](./LICENSE).
