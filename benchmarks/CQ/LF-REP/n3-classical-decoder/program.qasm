OPENQASM 3;
include "stdgates.inc";
qubit[6] q;
bit[2] syndrome;
bit[2] prefix;
bit at_least_one;
bit term;
bit at_least_two;
bit use_prefix;

// The precondition supplies the syndrome and the corresponding errored
// encoded Bell state, with both syndrome ancillas reset.
COPY syndrome[0], prefix[0];
XOR syndrome[0], syndrome[1], prefix[1];

// Count whether at least two prefix bits were set.
SET at_least_one, 0;
SET at_least_two, 0;
COPY prefix[0], term;
AND at_least_one, term;
OR term, at_least_two;
OR prefix[0], at_least_one;
COPY prefix[1], term;
AND at_least_one, term;
OR term, at_least_two;
OR prefix[1], at_least_one;

// Choose the light prefix or its complement.
COPY at_least_two, use_prefix;
NOT use_prefix;
if (use_prefix) {
    if (prefix[0]) { x q[1]; }
    if (prefix[1]) { x q[2]; }
} else {
    x q[0];
    if (!prefix[0]) { x q[1]; }
    if (!prefix[1]) { x q[2]; }
}
forget;
