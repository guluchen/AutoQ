OPENQASM 3;
include "stdgates.inc";
qubit[6] q;
bit[2] c;
cx q[0], q[4];
cx q[1], q[4];
cx q[1], q[5];
cx q[2], q[5];
c[0] = measure q[4];
if (c[0]) {
x q[4];
}
c[1] = measure q[5];
if (c[1]) {
x q[5];
}
if (c[0]) {
if (c[1]) {
x q[1];
}
else {
x q[1];
x q[2];
}
}
else {
if (c[1]) {
x q[2];
}
}
