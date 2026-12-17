OPENQASM 3;
include "stdgates.inc";
qubit[8] q;
bit[4] c;
h q[4];
cx q[4], q[5];
h q[6];
cx q[6], q[7];
cx q[5], q[6];
h q[5];
c[0] = measure q[5];
if (c[0]) {
x q[5];
}
c[1] = measure q[6];
if (c[1]) {
x q[6];
}
cx q[1], q[4];
c[2] = measure q[4];
if (c[2]) {
x q[4];
}
cx q[7], q[3];
h q[7];
c[3] = measure q[7];
if (c[3]) {
x q[7];
}
if (c[1]) {
x q[3];
}
if (c[2]) {
x q[3];
}
if (c[3]) {
z q[1];
}
if (c[0]) {
z q[1];
}
