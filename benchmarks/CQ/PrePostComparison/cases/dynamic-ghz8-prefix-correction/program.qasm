OPENQASM 3;
include "stdgates.inc";
qubit[15] q;
bit[14] c;
h q[0];
h q[1];
h q[2];
h q[3];
h q[4];
h q[5];
h q[6];
h q[7];
cx q[0], q[8];
cx q[1], q[9];
cx q[2], q[10];
cx q[3], q[11];
cx q[4], q[12];
cx q[5], q[13];
cx q[6], q[14];
cx q[1], q[8];
cx q[2], q[9];
cx q[3], q[10];
cx q[4], q[11];
cx q[5], q[12];
cx q[6], q[13];
cx q[7], q[14];
c[7] = measure q[8];
if (c[7]) {
x q[8];
}
if (c[7]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[7], 0;
c[8] = measure q[9];
if (c[8]) {
x q[9];
}
if (c[8]) {
SET c[1], 1;
}
else {
SET c[1], 0;
}
SET c[8], 0;
c[9] = measure q[10];
if (c[9]) {
x q[10];
}
if (c[9]) {
SET c[2], 1;
}
else {
SET c[2], 0;
}
SET c[9], 0;
c[10] = measure q[11];
if (c[10]) {
x q[11];
}
if (c[10]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[10], 0;
c[11] = measure q[12];
if (c[11]) {
x q[12];
}
if (c[11]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[11], 0;
c[12] = measure q[13];
if (c[12]) {
x q[13];
}
if (c[12]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[12], 0;
c[13] = measure q[14];
if (c[13]) {
x q[14];
}
if (c[13]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[13], 0;
if (c[0]) {
x q[1];
}
if (c[0]) {
if (!c[1]) {
x q[2];
}
}
else {
if (c[1]) {
x q[2];
}
}
if (c[0]) {
if (c[1]) {
if (c[2]) {
x q[3];
}
}
else {
if (!c[2]) {
x q[3];
}
}
}
else {
if (c[1]) {
if (!c[2]) {
x q[3];
}
}
else {
if (c[2]) {
x q[3];
}
}
}
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (!c[3]) {
x q[4];
}
}
else {
if (c[3]) {
x q[4];
}
}
}
else {
if (c[2]) {
if (c[3]) {
x q[4];
}
}
else {
if (!c[3]) {
x q[4];
}
}
}
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
x q[4];
}
}
else {
if (!c[3]) {
x q[4];
}
}
}
else {
if (c[2]) {
if (!c[3]) {
x q[4];
}
}
else {
if (c[3]) {
x q[4];
}
}
}
}
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
x q[5];
}
}
else {
if (!c[4]) {
x q[5];
}
}
}
else {
if (c[3]) {
if (!c[4]) {
x q[5];
}
}
else {
if (c[4]) {
x q[5];
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (!c[4]) {
x q[5];
}
}
else {
if (c[4]) {
x q[5];
}
}
}
else {
if (c[3]) {
if (c[4]) {
x q[5];
}
}
else {
if (!c[4]) {
x q[5];
}
}
}
}
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (!c[4]) {
x q[5];
}
}
else {
if (c[4]) {
x q[5];
}
}
}
else {
if (c[3]) {
if (c[4]) {
x q[5];
}
}
else {
if (!c[4]) {
x q[5];
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
x q[5];
}
}
else {
if (!c[4]) {
x q[5];
}
}
}
else {
if (c[3]) {
if (!c[4]) {
x q[5];
}
}
else {
if (c[4]) {
x q[5];
}
}
}
}
}
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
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
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
x q[6];
}
}
else {
if (!c[5]) {
x q[6];
}
}
}
else {
if (c[4]) {
if (!c[5]) {
x q[6];
}
}
else {
if (c[5]) {
x q[6];
}
}
}
}
}
}
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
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
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
}
}
else {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
x q[7];
}
}
else {
if (!c[6]) {
x q[7];
}
}
}
else {
if (c[5]) {
if (!c[6]) {
x q[7];
}
}
else {
if (c[6]) {
x q[7];
}
}
}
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
SET c[6], 0;
