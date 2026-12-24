OPENQASM 3;
include "stdgates.inc";
qubit[10] q;
bit[28] c;
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
SET c[6], 0;
SET c[7], 0;
SET c[8], 0;
h q[0];
x q[9];
h q[9];
cx q[0], q[9];
h q[0];
c[9] = measure q[0];
if (c[9]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[9], 0;
c[10] = measure q[0];
if (c[10]) {
x q[0];
}
SET c[10], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[11] = measure q[0];
if (c[11]) {
SET c[1], 1;
}
else {
SET c[1], 0;
}
SET c[11], 0;
c[12] = measure q[0];
if (c[12]) {
x q[0];
}
SET c[12], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[13] = measure q[0];
if (c[13]) {
SET c[2], 1;
}
else {
SET c[2], 0;
}
SET c[13], 0;
c[14] = measure q[0];
if (c[14]) {
x q[0];
}
SET c[14], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[15] = measure q[0];
if (c[15]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[15], 0;
c[16] = measure q[0];
if (c[16]) {
x q[0];
}
SET c[16], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[17] = measure q[0];
if (c[17]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[17], 0;
c[18] = measure q[0];
if (c[18]) {
x q[0];
}
SET c[18], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[19] = measure q[0];
if (c[19]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[19], 0;
c[20] = measure q[0];
if (c[20]) {
x q[0];
}
SET c[20], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[21] = measure q[0];
if (c[21]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[21], 0;
c[22] = measure q[0];
if (c[22]) {
x q[0];
}
SET c[22], 0;
h q[0];
cx q[0], q[9];
h q[0];
c[23] = measure q[0];
if (c[23]) {
SET c[7], 1;
}
else {
SET c[7], 0;
}
SET c[23], 0;
c[24] = measure q[0];
if (c[24]) {
x q[0];
}
SET c[24], 0;
h q[0];
cx q[0], q[9];
h q[0];
h q[9];
c[25] = measure q[0];
if (c[25]) {
x q[0];
}
if (c[25]) {
SET c[8], 1;
}
else {
SET c[8], 0;
}
SET c[25], 0;
c[26] = measure q[9];
if (c[26]) {
x q[9];
}
SET c[26], 0;
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
if (!c[8]) {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
}
else {
SET c[27], 1;
}
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
SET c[6], 0;
SET c[7], 0;
SET c[8], 0;
if (c[27]) {
x q[0];
}
SET c[27], 0;
