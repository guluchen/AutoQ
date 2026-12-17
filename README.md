# AutoQ Classical–Quantum Program Verifier

This AutoQ branch verifies loop-free classical–quantum programs. The input is a
precondition, an OpenQASM 3 program with classical instructions, and a
postcondition. Each condition is a single-root stemmed level-synchronized tree
automaton (sLSTA) describing classical stores paired with quantum states.
Verification executes the program on the precondition and checks same-color
inclusion in the postcondition.

## Build and run

Install a C++20 compiler, CMake, Boost, and the AutoQ build dependencies. The
[dependency script](install-dependencies.sh) covers Ubuntu/Debian and macOS.

```sh
make
make test
```

The executable is `build/cli/autoq`. This example starts in either classical
branch with the qubit in `|0⟩`. It applies `X` when the bit is 1 and `H` when
it is 0, then checks the corresponding output for each color sequence.

```sh
example=benchmarks/CQ/Examples/if-else
./build/cli/autoq ver --slsta-sizes \
  "$example/pre.slsta" "$example/program.qasm" "$example/post.slsta"
```

The expected verdict is `[OK]`.

## Programs

Use one indexed `qubit[n]` register and scalar or array `bit` declarations.
The verifier supports AutoQ quantum gates, measurement into classical storage,
`if (bit)` and `if (!bit)` with optional `else` blocks, and the following
classical instructions.

| Instruction | Effect |
| --- | --- |
| `c[i] = measure q[j];` | Writes the outcome to `c[i]` and keeps both unnormalized projections, including zero vectors. |
| `SET d, v;` | Writes the literal 0 or 1 to `d`. |
| `NOT d;` | Flips `d`. |
| `COPY s, d;` | Copies `s` into `d`. |
| `AND s, d;`, `OR s, d;`, `XOR s, d;` | Updates `d` using `s` and the old value of `d`. |
| `XOR s1, s2, ..., d;` | Writes the XOR of two or more sources into `d`. |
| `forget;` | Removes the entire classical stem and its color prefix. Quantum instructions can follow. |

The source of each `COPY`, `AND`, `OR`, or `XOR` must precede the
destination in declaration order. For example, `XOR c[1], c[2], c[3];`
writes the XOR of `c[1]` and `c[2]` into `c[3]`.

## Preconditions, postconditions, and colors

Each `.slsta` file declares exactly one root with `Root States`. A unary
transition such as `[0,3](child) -> parent` carries a Boolean store value in
the first field and a decimal color mask in the second. The unary positions
follow the order of the QASM bit declarations, with array indices increasing.
The remainder is a binary quantum tree using the
[LSTA transition format](docs/lsta_description.md). A program that ends with
`forget;` uses a postcondition with an empty stem.

At every tree level, the chosen color must be permitted by all transitions on
that level. The verifier compares the output and postcondition under the same
color sequence. It requires equal classical stores and quantum amplitudes that
agree up to one common nonzero complex factor.

## Reduction and benchmark measurements

The executor shares identical quantum suffixes across tails using their labels,
color masks, and ordered children. It reduces after measurement and after
joining the branches of an `if`, and reduces the stem after classical
instructions that grow it.

With `--slsta-sizes`, the verifier reports the parsed and loaded
precondition and postcondition, the output after execution
(`after_execution`), and the graph passed to inclusion
(`before_inclusion`). Each line reports states and transitions.

Run LF-REP with 13 data qubits, one reference qubit, and 12 syndrome ancillas
using the compact, single-root precondition and postcondition.

```sh
rep=benchmarks/CQ/LF-REP/factored-n13-good
./build/cli/autoq ver --slsta-sizes \
  "$rep/pre.slsta" "$rep/program.qasm" "$rep/post.slsta"
```

Browse [benchmarks/CQ](benchmarks/CQ/README.md) for all CQ cases, their
expected verdicts, and the benchmark measurements.

## References and license

- [Verifying Quantum Circuits with Level-Synchronized Tree Automata (POPL 2025)](https://doi.org/10.1145/3704868)
- [AutoQ 2.0 (TACAS 2025)](https://doi.org/10.1007/978-3-031-90660-2_5)

AutoQ is released under the [MIT License](LICENSE).
