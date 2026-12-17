OPENQASM 3;
include "stdgates.inc";
qubit[4] q;
bit[4] c;
h q[2];
cx q[2], q[3];
cx q[1], q[2];
h q[1];
c[0] = measure q[1];
if (c[0]) {
x q[1];
}
c[1] = measure q[2];
if (c[1]) {
x q[2];
}
swap q[1], q[3];
h q[2];
cx q[2], q[3];
cx q[1], q[2];
h q[1];
c[2] = measure q[1];
if (c[2]) {
x q[1];
}
c[3] = measure q[2];
if (c[3]) {
x q[2];
}
swap q[1], q[3];
if (c[2]) {
z q[1];
}
if (c[3]) {
x q[1];
}
if (c[0]) {
z q[1];
}
if (c[1]) {
x q[1];
}
