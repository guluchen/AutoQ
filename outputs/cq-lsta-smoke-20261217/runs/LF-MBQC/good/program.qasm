OPENQASM 3;
include "stdgates.inc";
qubit[3] q;
bit[2] c;
h q[2];
cz q[1], q[2];
h q[1];
c[0] = measure q[1];
if (c[0]) {
x q[1];
}
swap q[1], q[2];
h q[2];
cz q[1], q[2];
if (c[0]) {
tdg q[1];
}
else {
t q[1];
}
h q[1];
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
swap q[1], q[2];
if (c[1]) {
x q[1];
}
if (c[0]) {
z q[1];
}
