OPENQASM 3;
include "stdgates.inc";
qubit[5] q;
bit[4] c;
bit[2] term;
bit parity;

h q[0];
h q[1];
h q[2];
h q[3];
ccx q[0], q[2], q[4];
ccx q[1], q[3], q[4];
c[0] = measure q[0];
if (c[0]) {
x q[0];
}
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
c[2] = measure q[2];
if (c[2]) {
x q[2];
}
c[3] = measure q[3];
if (c[3]) {
x q[3];
}
SET parity, 0;
COPY c[0], term[0];
AND c[2], term[0];
XOR term[0], parity;
COPY c[1], term[1];
AND c[3], term[1];
XOR term[1], parity;
if (parity) { x q[4]; }
forget;
