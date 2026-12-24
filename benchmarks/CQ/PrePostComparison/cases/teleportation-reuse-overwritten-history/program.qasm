OPENQASM 3;
include "stdgates.inc";
qubit[4] q;
bit[11] c;
h q[1];
cx q[1], q[2];
cx q[0], q[1];
h q[0];
c[5] = measure q[0];
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[5], 0;
c[6] = measure q[1];
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[6], 0;
c[7] = measure q[0];
if (c[7]) {
x q[0];
}
SET c[7], 0;
c[8] = measure q[0];
if (c[8]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[8], 0;
if (c[3]) {
z q[2];
}
SET c[3], 0;
if (c[4]) {
x q[2];
}
SET c[4], 0;
c[9] = measure q[0];
if (c[9]) {
x q[0];
}
SET c[9], 0;
c[10] = measure q[1];
if (c[10]) {
x q[1];
}
SET c[10], 0;
h q[0];
cx q[0], q[1];
