OPENQASM 3;
include "stdgates.inc";
qubit[7] q;
bit[8] c;
h q[3];
h q[4];
h q[5];
ccx q[3], q[0], q[6];
t q[6];
ccx q[3], q[0], q[6];
t q[3];
t q[1];
cx q[3], q[1];
tdg q[1];
cx q[3], q[1];
cz q[3], q[2];
t q[4];
t q[0];
cx q[4], q[0];
tdg q[0];
cx q[4], q[0];
cz q[4], q[1];
cz q[5], q[0];
swap q[3], q[5];
h q[3];
cx q[3], q[4];
t q[4];
cx q[3], q[4];
tdg q[4];
tdg q[3];
h q[4];
ccx q[3], q[5], q[6];
tdg q[6];
ccx q[3], q[5], q[6];
cx q[4], q[5];
t q[5];
cx q[4], q[5];
tdg q[5];
tdg q[4];
h q[5];
c[3] = measure q[3];
if (c[3]) {
x q[3];
}
c[4] = measure q[4];
if (c[4]) {
x q[4];
}
c[5] = measure q[5];
if (c[5]) {
x q[5];
}
c[6] = measure q[0];
if (c[6]) {
x q[0];
}
c[6] = measure q[1];
if (c[6]) {
x q[1];
}
c[6] = measure q[2];
if (c[6]) {
x q[2];
}
c[6] = measure q[6];
if (c[6]) {
x q[6];
}
SET c[6], 0;
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (!c[5]) {
SET c[7], 1;
}
}
else {
SET c[7], 1;
}
}
else {
SET c[7], 1;
}
}
else {
if (c[3]) {
SET c[7], 1;
}
else {
if (c[4]) {
if (!c[5]) {
SET c[7], 1;
}
}
else {
SET c[7], 1;
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
SET c[7], 1;
}
else {
if (!c[5]) {
SET c[7], 1;
}
}
}
else {
SET c[7], 1;
}
}
else {
if (c[3]) {
SET c[7], 1;
}
else {
if (c[4]) {
SET c[7], 1;
}
else {
if (!c[5]) {
SET c[7], 1;
}
}
}
}
}
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
SET c[7], 1;
}
}
else {
SET c[7], 1;
}
}
else {
SET c[7], 1;
}
}
else {
if (c[3]) {
SET c[7], 1;
}
else {
if (c[4]) {
if (c[5]) {
SET c[7], 1;
}
}
else {
SET c[7], 1;
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
SET c[7], 1;
}
else {
if (c[5]) {
SET c[7], 1;
}
}
}
else {
SET c[7], 1;
}
}
else {
if (c[3]) {
SET c[7], 1;
}
else {
if (c[4]) {
SET c[7], 1;
}
else {
if (c[5]) {
SET c[7], 1;
}
}
}
}
}
}
SET c[3], 0;
SET c[4], 0;
SET c[5], 0;
if (c[7]) {
x q[0];
}
SET c[7], 0;
