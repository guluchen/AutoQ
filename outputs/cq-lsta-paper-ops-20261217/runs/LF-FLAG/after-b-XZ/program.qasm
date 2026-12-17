OPENQASM 3;
include "stdgates.inc";
qubit[9] q;
bit[6] c;
bit bad;

h q[7];
h q[0];
cx q[0], q[6];
h q[0];
cx q[7], q[6];
cx q[1], q[6];
x q[1];
z q[6];
cx q[2], q[6];
cx q[7], q[6];
h q[3];
cx q[3], q[6];
h q[3];
c[0] = measure q[6];
if (c[0]) {
x q[6];
}
h q[7];
c[1] = measure q[7];
if (c[1]) {
x q[7];
}
if (c[1]) {
h q[0];
cx q[0], q[6];
h q[0];
cx q[1], q[6];
cx q[2], q[6];
h q[3];
cx q[3], q[6];
h q[3];
c[2] = measure q[6];
if (c[2]) {
x q[6];
}
h q[1];
cx q[1], q[6];
h q[1];
cx q[2], q[6];
cx q[3], q[6];
h q[4];
cx q[4], q[6];
h q[4];
c[3] = measure q[6];
if (c[3]) {
x q[6];
}
h q[0];
cx q[0], q[6];
h q[0];
h q[2];
cx q[2], q[6];
h q[2];
cx q[3], q[6];
cx q[4], q[6];
c[4] = measure q[6];
if (c[4]) {
x q[6];
}
cx q[0], q[6];
h q[1];
cx q[1], q[6];
h q[1];
h q[3];
cx q[3], q[6];
h q[3];
cx q[4], q[6];
c[5] = measure q[6];
if (c[5]) {
x q[6];
}
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
}
}
else {
if (c[5]) {
}
else {
x q[1];
z q[2];
x q[3];
}
}
}
else {
if (c[4]) {
if (c[5]) {
}
else {
x q[2];
x q[3];
}
}
else {
if (c[5]) {
y q[1];
z q[2];
x q[3];
}
else {
y q[2];
x q[3];
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
}
else {
x q[3];
}
}
else {
if (c[5]) {
}
else {
z q[2];
x q[3];
}
}
}
else {
if (c[4]) {
if (c[5]) {
}
}
else {
if (c[5]) {
z q[1];
z q[2];
x q[3];
}
}
}
}
}
SET bad, 0;
if (c[0]) {
SET bad, 1;
}
if (!c[1]) {
SET bad, 1;
}
if (!c[2]) {
SET bad, 1;
}
if (!c[3]) {
SET bad, 1;
}
if (c[4]) {
SET bad, 1;
}
if (c[5]) {
SET bad, 1;
}
if (bad) { x q[8]; }
forget;
