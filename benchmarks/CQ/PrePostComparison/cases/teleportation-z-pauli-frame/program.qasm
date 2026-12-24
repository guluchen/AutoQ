OPENQASM 3;
include "stdgates.inc";
qubit[4] q;
bit[11] c;
h q[1];
cx q[1], q[2];
cx q[0], q[1];
h q[0];
c[7] = measure q[0];
if (c[7]) {
x q[0];
}
if (c[7]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[3], 0;
SET c[7], 0;
c[8] = measure q[1];
if (c[8]) {
x q[1];
}
if (c[8]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[8], 0;
c[9] = measure q[2];
if (c[9]) {
x q[2];
}
if (c[9]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[9], 0;
if (c[4]) {
if (c[5]) {
SET c[6], 0;
}
else {
SET c[6], 1;
}
}
else {
if (c[5]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
}
SET c[4], 0;
SET c[5], 0;
if (!c[0]) {
if (!c[1]) {
if (c[2]) {
if (!c[6]) {
SET c[10], 1;
}
}
else {
if (c[6]) {
SET c[10], 1;
}
}
}
}
SET c[6], 0;
if (c[10]) {
x q[0];
}
SET c[10], 0;
