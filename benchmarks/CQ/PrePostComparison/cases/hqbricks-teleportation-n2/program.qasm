OPENQASM 3;
include "stdgates.inc";
qubit[8] q;
bit[7] c;
h q[2];
h q[3];
cx q[2], q[4];
cx q[3], q[5];
cx q[0], q[2];
cx q[1], q[3];
h q[0];
h q[1];
c[3] = measure q[0];
if (c[3]) {
x q[0];
}
c[4] = measure q[1];
if (c[4]) {
x q[1];
}
c[5] = measure q[2];
if (c[5]) {
x q[2];
}
c[6] = measure q[3];
if (c[6]) {
x q[3];
}
if (c[5]) {
x q[4];
}
SET c[5], 0;
if (c[6]) {
x q[5];
}
SET c[6], 0;
if (c[3]) {
z q[4];
}
SET c[3], 0;
if (c[4]) {
z q[5];
}
SET c[4], 0;
