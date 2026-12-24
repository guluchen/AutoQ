OPENQASM 3;
include "stdgates.inc";
qubit[8] q;
bit[25] c;
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
SET c[6], 0;
SET c[7], 0;
SET c[8], 0;
SET c[9], 0;
x q[0];
h q[1];
cx q[1], q[0];
t q[0];
t q[1];
h q[2];
h q[3];
cx q[2], q[3];
h q[2];
cx q[2], q[0];
t q[0];
s q[2];
h q[3];
t q[4];
s q[5];
cx q[5], q[4];
s q[4];
cx q[1], q[4];
t q[1];
cx q[0], q[1];
x q[4];
t q[5];
s q[6];
x q[7];
cx q[6], q[7];
h q[6];
h q[7];
cx q[5], q[7];
t q[5];
x q[7];
cx q[4], q[7];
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
c[12] = measure q[0];
if (c[12]) {
x q[0];
}
SET c[12], 0;
x q[0];
c[13] = measure q[1];
if (c[13]) {
SET c[1], 1;
}
else {
SET c[1], 0;
}
SET c[13], 0;
c[14] = measure q[1];
if (c[14]) {
x q[1];
}
SET c[14], 0;
c[15] = measure q[1];
if (c[15]) {
x q[1];
}
SET c[15], 0;
x q[1];
cx q[0], q[1];
x q[0];
s q[1];
cx q[1], q[6];
x q[1];
cx q[1], q[2];
cx q[3], q[0];
s q[0];
s q[3];
cx q[5], q[3];
t q[6];
cx q[6], q[0];
c[16] = measure q[0];
if (c[16]) {
x q[0];
}
if (c[16]) {
SET c[2], 1;
}
else {
SET c[2], 0;
}
SET c[16], 0;
c[17] = measure q[3];
if (c[17]) {
x q[3];
}
if (c[17]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[17], 0;
c[18] = measure q[6];
if (c[18]) {
x q[6];
}
if (c[18]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[18], 0;
c[19] = measure q[2];
if (c[19]) {
x q[2];
}
if (c[19]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[19], 0;
c[20] = measure q[4];
if (c[20]) {
x q[4];
}
if (c[20]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[20], 0;
c[21] = measure q[7];
if (c[21]) {
x q[7];
}
if (c[21]) {
SET c[7], 1;
}
else {
SET c[7], 0;
}
SET c[21], 0;
c[22] = measure q[5];
if (c[22]) {
x q[5];
}
if (c[22]) {
SET c[8], 1;
}
else {
SET c[8], 0;
}
SET c[22], 0;
c[23] = measure q[1];
if (c[23]) {
x q[1];
}
if (c[23]) {
SET c[9], 1;
}
else {
SET c[9], 0;
}
SET c[23], 0;
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
SET c[24], 1;
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[8]) {
SET c[24], 1;
}
else {
if (!c[9]) {
SET c[24], 1;
}
}
}
else {
SET c[24], 1;
}
}
else {
SET c[24], 1;
}
}
else {
SET c[24], 1;
}
}
}
else {
if (c[3]) {
SET c[24], 1;
}
else {
if (c[4]) {
SET c[24], 1;
}
else {
if (c[5]) {
if (c[6]) {
if (c[8]) {
SET c[24], 1;
}
else {
if (!c[9]) {
SET c[24], 1;
}
}
}
else {
SET c[24], 1;
}
}
else {
SET c[24], 1;
}
}
}
}
}
else {
SET c[24], 1;
}
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
SET c[24], 1;
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
SET c[24], 1;
}
else {
if (c[8]) {
SET c[24], 1;
}
else {
if (!c[9]) {
SET c[24], 1;
}
}
}
}
else {
SET c[24], 1;
}
}
else {
SET c[24], 1;
}
}
}
else {
if (c[3]) {
SET c[24], 1;
}
else {
if (c[4]) {
SET c[24], 1;
}
else {
if (c[5]) {
if (c[6]) {
SET c[24], 1;
}
else {
if (c[8]) {
SET c[24], 1;
}
else {
if (!c[9]) {
SET c[24], 1;
}
}
}
}
else {
SET c[24], 1;
}
}
}
}
}
else {
SET c[24], 1;
}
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
SET c[9], 0;
if (c[24]) {
x q[0];
}
SET c[24], 0;
