OPENQASM 3;
include "stdgates.inc";
qubit[2] q;
bit[13] c;
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
x q[0];
x q[1];
c[4] = measure q[0];
if (c[4]) {
SET c[2], 1;
}
else {
SET c[2], 0;
}
SET c[4], 0;
c[5] = measure q[0];
if (c[5]) {
x q[0];
}
SET c[5], 0;
c[6] = measure q[0];
if (c[6]) {
x q[0];
}
SET c[6], 0;
t q[0];
c[7] = measure q[0];
if (c[7]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[7], 0;
c[8] = measure q[0];
if (c[8]) {
x q[0];
}
SET c[8], 0;
c[9] = measure q[0];
if (c[9]) {
x q[0];
}
SET c[9], 0;
t q[0];
cx q[0], q[1];
c[10] = measure q[0];
if (c[10]) {
x q[0];
}
if (c[10]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[10], 0;
c[11] = measure q[1];
if (c[11]) {
x q[1];
}
if (c[11]) {
SET c[1], 1;
}
else {
SET c[1], 0;
}
SET c[11], 0;
if (c[0]) {
SET c[12], 1;
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
SET c[12], 1;
}
}
else {
SET c[12], 1;
}
}
else {
SET c[12], 1;
}
}
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
if (c[12]) {
x q[0];
}
SET c[12], 0;
