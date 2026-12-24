OPENQASM 3;
include "stdgates.inc";
qubit[7] q;
bit[10] c;
cx q[0], q[1];
cx q[0], q[2];
h q[3];
t q[3];
cx q[3], q[4];
cx q[3], q[5];
cx q[0], q[3];
cx q[1], q[4];
cx q[2], q[5];
c[7] = measure q[3];
if (c[7]) {
x q[3];
}
if (c[7]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[7], 0;
c[8] = measure q[4];
if (c[8]) {
x q[4];
}
if (c[8]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[8], 0;
c[9] = measure q[5];
if (c[9]) {
x q[5];
}
if (c[9]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[9], 0;
if (c[3]) {
if (c[4]) {
SET c[6], 1;
}
else {
if (c[5]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
}
}
else {
if (c[4]) {
if (c[5]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
}
else {
SET c[6], 0;
}
}
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
if (c[6]) {
s q[0];
}
SET c[6], 0;
