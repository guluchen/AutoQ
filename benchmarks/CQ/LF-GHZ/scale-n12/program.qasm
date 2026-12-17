OPENQASM 3;
include "stdgates.inc";
qubit[12] q;
bit[5] c;
h q[0];
cx q[0], q[1];
h q[2];
cx q[2], q[3];
h q[4];
cx q[4], q[5];
h q[6];
cx q[6], q[7];
h q[8];
cx q[8], q[9];
h q[10];
cx q[10], q[11];
cx q[1], q[2];
cx q[3], q[4];
cx q[5], q[6];
cx q[7], q[8];
cx q[9], q[10];
c[0] = measure q[2];
if (c[0]) {
x q[2];
}
c[1] = measure q[4];
if (c[1]) {
x q[4];
}
c[2] = measure q[6];
if (c[2]) {
x q[6];
}
c[3] = measure q[8];
if (c[3]) {
x q[8];
}
c[4] = measure q[10];
if (c[4]) {
x q[10];
}
if (c[0]) {
x q[3];
}
if (c[0]) {
x q[5];
}
if (c[1]) {
x q[5];
}
if (c[0]) {
x q[7];
}
if (c[1]) {
x q[7];
}
if (c[2]) {
x q[7];
}
if (c[0]) {
x q[9];
}
if (c[1]) {
x q[9];
}
if (c[2]) {
x q[9];
}
if (c[3]) {
x q[9];
}
if (c[0]) {
x q[11];
}
if (c[1]) {
x q[11];
}
if (c[2]) {
x q[11];
}
if (c[3]) {
x q[11];
}
if (c[4]) {
x q[11];
}
cx q[1], q[2];
cx q[3], q[4];
cx q[5], q[6];
cx q[7], q[8];
cx q[9], q[10];
forget;
