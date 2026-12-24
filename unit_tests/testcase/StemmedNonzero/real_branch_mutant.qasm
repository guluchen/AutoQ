OPENQASM 3;
include "stdgates.inc";
qubit[1] q;
bit m;
m = measure q[0];
if (!m) {
x q[0];
}
forget;
