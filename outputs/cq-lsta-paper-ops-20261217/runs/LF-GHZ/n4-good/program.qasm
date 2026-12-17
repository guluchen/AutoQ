OPENQASM 3;
include "stdgates.inc";
qubit[4] q;
bit[1] c;

h q[0];
cx q[0], q[1];
h q[2];
cx q[2], q[3];
cx q[1], q[2];
c[0] = measure q[2];
if (c[0]) {
x q[2];
}
if (c[0]) {
x q[3];
}
cx q[1], q[2];
forget;
