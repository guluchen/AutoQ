OPENQASM 3;
include "stdgates.inc";
qubit[3] q;
bit[2] c;
bit[1] term;
bit parity;

h q[0];
h q[1];
ccx q[0], q[1], q[2];
c[0] = measure q[0];
if (c[0]) {
x q[0];
}
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
SET parity, 0;
COPY c[0], term[0];
AND c[1], term[0];
XOR term[0], parity;
if (parity) { x q[2]; }
forget;
