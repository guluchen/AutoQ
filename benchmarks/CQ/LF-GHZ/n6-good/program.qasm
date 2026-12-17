OPENQASM 3;
include "stdgates.inc";
qubit[6] q;
bit[2] c;

h q[0];
cx q[0], q[1];
h q[2];
cx q[2], q[3];
h q[4];
cx q[4], q[5];
cx q[1], q[2];
cx q[3], q[4];
c[0] = measure q[2];
if (c[0]) {
x q[2];
}
c[1] = measure q[4];
if (c[1]) {
x q[4];
}
if (c[0]) {
x q[3];
}
XOR c[0], c[1];
if (c[1]) {
x q[5];
}
cx q[1], q[2];
cx q[3], q[4];
forget;
