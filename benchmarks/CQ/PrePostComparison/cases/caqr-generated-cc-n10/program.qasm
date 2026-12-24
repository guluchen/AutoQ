OPENQASM 3;
include "stdgates.inc";
qubit[10] q;
bit[29] c;
SET c[0], 0;
SET c[1], 0;
SET c[1], 0;
SET c[2], 0;
SET c[2], 0;
SET c[3], 0;
SET c[3], 0;
SET c[4], 0;
SET c[4], 0;
SET c[5], 0;
SET c[5], 0;
SET c[6], 0;
SET c[6], 0;
SET c[7], 0;
SET c[7], 0;
SET c[8], 0;
SET c[8], 0;
SET c[9], 0;
h q[0];
cx q[0], q[9];
c[10] = measure q[0];
if (c[10]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[10], 0;
c[11] = measure q[0];
if (c[11]) {
x q[0];
}
SET c[11], 0;
h q[0];
cx q[0], q[9];
c[12] = measure q[0];
if (c[12]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[12], 0;
c[13] = measure q[0];
if (c[13]) {
x q[0];
}
SET c[13], 0;
h q[0];
cx q[0], q[9];
c[14] = measure q[0];
if (c[14]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[14], 0;
c[15] = measure q[0];
if (c[15]) {
x q[0];
}
SET c[15], 0;
h q[0];
cx q[0], q[9];
c[16] = measure q[0];
if (c[16]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[16], 0;
c[17] = measure q[0];
if (c[17]) {
x q[0];
}
SET c[17], 0;
h q[0];
cx q[0], q[9];
c[18] = measure q[0];
if (c[18]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[18], 0;
c[19] = measure q[0];
if (c[19]) {
x q[0];
}
SET c[19], 0;
h q[0];
cx q[0], q[9];
c[20] = measure q[0];
if (c[20]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[20], 0;
c[21] = measure q[0];
if (c[21]) {
x q[0];
}
SET c[21], 0;
h q[0];
cx q[0], q[9];
c[22] = measure q[0];
if (c[22]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[22], 0;
c[23] = measure q[0];
if (c[23]) {
x q[0];
}
SET c[23], 0;
h q[0];
cx q[0], q[9];
c[24] = measure q[0];
if (c[24]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[0], 0;
SET c[24], 0;
c[25] = measure q[0];
if (c[25]) {
x q[0];
}
SET c[25], 0;
h q[0];
cx q[0], q[9];
c[26] = measure q[9];
if (c[26]) {
x q[9];
}
if (c[26]) {
SET c[9], 1;
}
else {
SET c[9], 0;
}
SET c[9], 0;
SET c[26], 0;
c[27] = measure q[0];
if (c[27]) {
x q[0];
}
SET c[27], 0;
if (c[28]) {
x q[0];
}
SET c[28], 0;
