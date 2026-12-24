OPENQASM 3;
include "stdgates.inc";
qubit[4] q;
bit[17] c;
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
t q[0];
t q[1];
cx q[0], q[1];
t q[2];
h q[3];
c[6] = measure q[0];
if (c[6]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[6], 0;
c[7] = measure q[0];
if (c[7]) {
x q[0];
}
SET c[7], 0;
c[8] = measure q[0];
if (c[8]) {
x q[0];
}
SET c[8], 0;
s q[0];
cx q[2], q[0];
c[9] = measure q[0];
if (c[9]) {
SET c[1], 1;
}
else {
SET c[1], 0;
}
SET c[9], 0;
c[10] = measure q[0];
if (c[10]) {
x q[0];
}
SET c[10], 0;
c[11] = measure q[0];
if (c[11]) {
x q[0];
}
SET c[11], 0;
x q[0];
cx q[3], q[0];
c[12] = measure q[0];
if (c[12]) {
x q[0];
}
if (c[12]) {
SET c[2], 1;
}
else {
SET c[2], 0;
}
SET c[12], 0;
c[13] = measure q[3];
if (c[13]) {
x q[3];
}
if (c[13]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[13], 0;
c[14] = measure q[2];
if (c[14]) {
x q[2];
}
if (c[14]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[14], 0;
c[15] = measure q[1];
if (c[15]) {
x q[1];
}
if (c[15]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[15], 0;
if (c[0]) {
SET c[16], 1;
}
else {
if (c[1]) {
SET c[16], 1;
}
else {
if (c[2]) {
if (c[3]) {
SET c[16], 1;
}
else {
if (c[4]) {
SET c[16], 1;
}
else {
if (c[5]) {
SET c[16], 1;
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
SET c[16], 1;
}
else {
if (c[5]) {
SET c[16], 1;
}
}
}
else {
SET c[16], 1;
}
}
}
}
SET c[0], 0;
SET c[1], 0;
SET c[2], 0;
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
if (c[16]) {
x q[0];
}
SET c[16], 0;
