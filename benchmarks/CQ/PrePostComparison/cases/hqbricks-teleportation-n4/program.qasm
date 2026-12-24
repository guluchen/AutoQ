OPENQASM 3;
include "stdgates.inc";
qubit[16] q;
bit[11] c;
h q[4];
h q[5];
h q[6];
h q[7];
cx q[4], q[8];
cx q[5], q[9];
cx q[6], q[10];
cx q[7], q[11];
cx q[0], q[4];
cx q[1], q[5];
cx q[2], q[6];
cx q[3], q[7];
h q[0];
h q[1];
h q[2];
h q[3];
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
c[7] = measure q[4];
if (c[7]) {
x q[4];
}
c[8] = measure q[5];
if (c[8]) {
x q[5];
}
c[9] = measure q[6];
if (c[9]) {
x q[6];
}
c[10] = measure q[7];
if (c[10]) {
x q[7];
}
if (c[7]) {
x q[8];
}
SET c[7], 0;
if (c[8]) {
x q[9];
}
SET c[8], 0;
if (c[9]) {
x q[10];
}
SET c[9], 0;
if (c[10]) {
x q[11];
}
SET c[10], 0;
if (c[3]) {
z q[8];
}
SET c[3], 0;
if (c[4]) {
z q[9];
}
SET c[4], 0;
if (c[5]) {
z q[10];
}
SET c[5], 0;
if (c[6]) {
z q[11];
}
SET c[6], 0;
