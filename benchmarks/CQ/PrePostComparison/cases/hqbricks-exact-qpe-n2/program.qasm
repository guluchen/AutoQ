OPENQASM 3;
include "stdgates.inc";
qubit[5] q;
bit[6] c;
h q[2];
h q[3];
t q[2];
t q[0];
cx q[2], q[0];
tdg q[0];
cx q[2], q[0];
cz q[2], q[1];
cz q[3], q[0];
swap q[2], q[3];
h q[2];
cx q[2], q[3];
t q[3];
cx q[2], q[3];
tdg q[3];
tdg q[2];
h q[3];
c[2] = measure q[2];
if (c[2]) {
x q[2];
}
c[3] = measure q[3];
if (c[3]) {
x q[3];
}
c[4] = measure q[0];
if (c[4]) {
x q[0];
}
c[4] = measure q[1];
if (c[4]) {
x q[1];
}
SET c[4], 0;
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (!c[3]) {
SET c[5], 1;
}
}
else {
SET c[5], 1;
}
}
else {
if (c[2]) {
SET c[5], 1;
}
else {
if (!c[3]) {
SET c[5], 1;
}
}
}
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
SET c[5], 1;
}
}
else {
SET c[5], 1;
}
}
else {
if (c[2]) {
SET c[5], 1;
}
else {
if (c[3]) {
SET c[5], 1;
}
}
}
}
SET c[2], 0;
SET c[3], 0;
if (c[5]) {
x q[0];
}
SET c[5], 0;
