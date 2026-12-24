OPENQASM 3;
include "stdgates.inc";
qubit[6] q;
bit[8] c;
h q[1];
cx q[1], q[2];
cx q[0], q[1];
c[6] = measure q[1];
if (c[6]) {
x q[1];
}
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[6], 0;
if (c[4]) {
x q[2];
}
SET c[4], 0;
cx q[2], q[3];
h q[2];
c[7] = measure q[2];
if (c[7]) {
x q[2];
}
if (c[7]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[7], 0;
if (c[5]) {
z q[0];
}
SET c[5], 0;
