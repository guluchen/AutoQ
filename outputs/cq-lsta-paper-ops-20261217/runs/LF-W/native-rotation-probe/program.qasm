OPENQASM 3;
include "stdgates.inc";
qubit[9] q;
bit[5] c;
bit parity;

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
ry(0.6435011087932844) q[4];
ry(0.6435011087932844) q[5];
ry(0.6435011087932844) q[6];
ry(0.6435011087932844) q[7];
cz q[0], q[4];
cz q[1], q[5];
cz q[2], q[6];
cz q[3], q[7];
h q[0];
h q[1];
h q[2];
h q[3];
c[1] = measure q[0];
if (c[1]) {
x q[0];
}
c[2] = measure q[1];
if (c[2]) {
x q[1];
}
c[3] = measure q[2];
if (c[3]) {
x q[2];
}
c[4] = measure q[3];
if (c[4]) {
x q[3];
}
SET parity, 0;
XOR c[1], parity;
XOR c[2], parity;
XOR c[3], parity;
XOR c[4], parity;
if (parity) { x q[8]; }
forget;
