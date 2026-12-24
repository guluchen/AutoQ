OPENQASM 3;
include "stdgates.inc";
qubit[6] q;
bit[9] c;
cx q[0], q[1];
cx q[0], q[2];
x q[0];
SET c[5], 0;
SET c[6], 0;
cx q[0], q[3];
cx q[1], q[3];
cx q[1], q[4];
cx q[2], q[4];
c[7] = measure q[3];
if (c[7]) {
x q[3];
}
if (c[7]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[7], 0;
c[8] = measure q[4];
if (c[8]) {
x q[4];
}
if (c[8]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[8], 0;
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[5], 0;
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[6], 0;
if (c[3]) {
if (!c[4]) {
x q[0];
}
}
if (!c[3]) {
if (c[4]) {
x q[2];
}
}
if (c[3]) {
if (c[4]) {
x q[1];
}
}
SET c[3], 0;
SET c[4], 0;
z q[0];
