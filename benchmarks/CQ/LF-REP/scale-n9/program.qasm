OPENQASM 3;
include "stdgates.inc";
qubit[18] q;
bit[8] c;
cx q[0], q[10];
cx q[1], q[10];
cx q[1], q[11];
cx q[2], q[11];
cx q[2], q[12];
cx q[3], q[12];
cx q[3], q[13];
cx q[4], q[13];
cx q[4], q[14];
cx q[5], q[14];
cx q[5], q[15];
cx q[6], q[15];
cx q[6], q[16];
cx q[7], q[16];
cx q[7], q[17];
cx q[8], q[17];
c[0] = measure q[10];
if (c[0]) {
x q[10];
}
c[1] = measure q[11];
if (c[1]) {
x q[11];
}
c[2] = measure q[12];
if (c[2]) {
x q[12];
}
c[3] = measure q[13];
if (c[3]) {
x q[13];
}
c[4] = measure q[14];
if (c[4]) {
x q[14];
}
c[5] = measure q[15];
if (c[5]) {
x q[15];
}
c[6] = measure q[16];
if (c[6]) {
x q[16];
}
c[7] = measure q[17];
if (c[7]) {
x q[17];
}
if (c[0]) {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[3];
x q[5];
x q[7];
}
else {
x q[0];
x q[2];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[3];
x q[5];
x q[8];
}
else {
x q[1];
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[2];
x q[4];
x q[7];
}
else {
x q[1];
x q[3];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[2];
x q[4];
x q[8];
}
else {
x q[0];
x q[2];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[3];
x q[6];
x q[8];
}
else {
x q[1];
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[3];
x q[6];
x q[7];
}
else {
x q[0];
x q[2];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[3];
x q[7];
}
else {
x q[1];
x q[3];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[1];
x q[3];
x q[8];
}
else {
x q[1];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[2];
x q[5];
x q[7];
}
else {
x q[1];
x q[3];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[2];
x q[5];
x q[8];
}
else {
x q[0];
x q[2];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[3];
x q[4];
x q[7];
}
else {
x q[0];
x q[2];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[3];
x q[4];
x q[8];
}
else {
x q[1];
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[2];
x q[6];
x q[8];
}
else {
x q[0];
x q[2];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[2];
x q[6];
x q[7];
}
else {
x q[1];
x q[3];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[2];
x q[7];
}
else {
x q[0];
x q[2];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[0];
x q[2];
x q[8];
}
else {
x q[0];
x q[2];
}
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
if (c[7]) {
x q[1];
x q[4];
x q[6];
x q[8];
}
else {
x q[1];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[4];
x q[6];
x q[7];
}
else {
x q[0];
x q[2];
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[4];
x q[7];
}
else {
x q[1];
x q[4];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[1];
x q[4];
x q[8];
}
else {
x q[1];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[4];
x q[5];
x q[7];
}
else {
x q[0];
x q[2];
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[4];
x q[5];
x q[8];
}
else {
x q[1];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[2];
x q[3];
x q[7];
}
else {
x q[1];
x q[4];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[2];
x q[3];
x q[8];
}
else {
x q[0];
x q[2];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[5];
x q[7];
}
else {
x q[1];
x q[5];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[1];
x q[5];
x q[8];
}
else {
x q[1];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[5];
x q[6];
x q[8];
}
else {
x q[1];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[5];
x q[6];
x q[7];
}
else {
x q[0];
x q[2];
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[6];
x q[8];
}
else {
x q[1];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[6];
x q[7];
}
else {
x q[1];
x q[6];
x q[7];
x q[8];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[7];
}
else {
x q[1];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[1];
x q[8];
}
else {
x q[1];
}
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
if (c[7]) {
x q[0];
x q[3];
x q[5];
x q[7];
}
else {
x q[1];
x q[2];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[3];
x q[5];
x q[8];
}
else {
x q[0];
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[2];
x q[4];
x q[7];
}
else {
x q[0];
x q[3];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[2];
x q[4];
x q[8];
}
else {
x q[1];
x q[2];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[3];
x q[6];
x q[8];
}
else {
x q[0];
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[3];
x q[6];
x q[7];
}
else {
x q[1];
x q[2];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[3];
x q[7];
}
else {
x q[0];
x q[3];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[0];
x q[3];
x q[8];
}
else {
x q[0];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[2];
x q[5];
x q[7];
}
else {
x q[0];
x q[3];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[2];
x q[5];
x q[8];
}
else {
x q[1];
x q[2];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[3];
x q[4];
x q[7];
}
else {
x q[1];
x q[2];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[3];
x q[4];
x q[8];
}
else {
x q[0];
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[1];
x q[2];
x q[6];
x q[8];
}
else {
x q[1];
x q[2];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[2];
x q[6];
x q[7];
}
else {
x q[0];
x q[3];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[2];
x q[7];
}
else {
x q[1];
x q[2];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[1];
x q[2];
x q[8];
}
else {
x q[1];
x q[2];
}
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
if (c[7]) {
x q[0];
x q[4];
x q[6];
x q[8];
}
else {
x q[0];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[4];
x q[6];
x q[7];
}
else {
x q[1];
x q[2];
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[4];
x q[7];
}
else {
x q[0];
x q[4];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[0];
x q[4];
x q[8];
}
else {
x q[0];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[4];
x q[5];
x q[7];
}
else {
x q[1];
x q[2];
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[4];
x q[5];
x q[8];
}
else {
x q[0];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[1];
x q[2];
x q[3];
x q[7];
}
else {
x q[0];
x q[4];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[1];
x q[2];
x q[3];
x q[8];
}
else {
x q[1];
x q[2];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[5];
x q[7];
}
else {
x q[0];
x q[5];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[0];
x q[5];
x q[8];
}
else {
x q[0];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[5];
x q[6];
x q[8];
}
else {
x q[0];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[5];
x q[6];
x q[7];
}
else {
x q[1];
x q[2];
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[6];
x q[8];
}
else {
x q[0];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[6];
x q[7];
}
else {
x q[0];
x q[6];
x q[7];
x q[8];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[7];
}
else {
x q[0];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[0];
x q[8];
}
else {
x q[0];
}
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
if (c[6]) {
if (c[7]) {
x q[2];
x q[4];
x q[6];
x q[8];
}
else {
x q[2];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[4];
x q[6];
x q[7];
}
else {
x q[0];
x q[1];
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[2];
x q[4];
x q[7];
}
else {
x q[2];
x q[4];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[2];
x q[4];
x q[8];
}
else {
x q[2];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[2];
x q[4];
x q[5];
x q[7];
}
else {
x q[0];
x q[1];
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[4];
x q[5];
x q[8];
}
else {
x q[2];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[1];
x q[3];
x q[7];
}
else {
x q[2];
x q[4];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[1];
x q[3];
x q[8];
}
else {
x q[0];
x q[1];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[2];
x q[5];
x q[7];
}
else {
x q[2];
x q[5];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[2];
x q[5];
x q[8];
}
else {
x q[2];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[2];
x q[5];
x q[6];
x q[8];
}
else {
x q[2];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[5];
x q[6];
x q[7];
}
else {
x q[0];
x q[1];
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[2];
x q[6];
x q[8];
}
else {
x q[2];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[6];
x q[7];
}
else {
x q[2];
x q[6];
x q[7];
x q[8];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[2];
x q[7];
}
else {
x q[2];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[2];
x q[8];
}
else {
x q[2];
}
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
if (c[7]) {
x q[2];
x q[3];
x q[5];
x q[7];
}
else {
x q[0];
x q[1];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[3];
x q[5];
x q[8];
}
else {
x q[2];
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[1];
x q[4];
x q[7];
}
else {
x q[2];
x q[3];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[1];
x q[4];
x q[8];
}
else {
x q[0];
x q[1];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[2];
x q[3];
x q[6];
x q[8];
}
else {
x q[2];
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[3];
x q[6];
x q[7];
}
else {
x q[0];
x q[1];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[2];
x q[3];
x q[7];
}
else {
x q[2];
x q[3];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[2];
x q[3];
x q[8];
}
else {
x q[2];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[1];
x q[5];
x q[7];
}
else {
x q[2];
x q[3];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[1];
x q[5];
x q[8];
}
else {
x q[0];
x q[1];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[2];
x q[3];
x q[4];
x q[7];
}
else {
x q[0];
x q[1];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[2];
x q[3];
x q[4];
x q[8];
}
else {
x q[2];
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[0];
x q[1];
x q[6];
x q[8];
}
else {
x q[0];
x q[1];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[1];
x q[6];
x q[7];
}
else {
x q[2];
x q[3];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[1];
x q[7];
}
else {
x q[0];
x q[1];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[0];
x q[1];
x q[8];
}
else {
x q[0];
x q[1];
}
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
if (c[7]) {
x q[3];
x q[5];
x q[7];
}
else {
x q[3];
x q[5];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[3];
x q[5];
x q[8];
}
else {
x q[3];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[3];
x q[5];
x q[6];
x q[8];
}
else {
x q[3];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[3];
x q[5];
x q[6];
x q[7];
}
else {
x q[0];
x q[1];
x q[2];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[3];
x q[6];
x q[8];
}
else {
x q[3];
x q[6];
}
}
else {
if (c[7]) {
x q[3];
x q[6];
x q[7];
}
else {
x q[3];
x q[6];
x q[7];
x q[8];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[3];
x q[7];
}
else {
x q[3];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[3];
x q[8];
}
else {
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[3];
x q[4];
x q[6];
x q[8];
}
else {
x q[3];
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[3];
x q[4];
x q[6];
x q[7];
}
else {
x q[0];
x q[1];
x q[2];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[3];
x q[4];
x q[7];
}
else {
x q[3];
x q[4];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[3];
x q[4];
x q[8];
}
else {
x q[3];
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[3];
x q[4];
x q[5];
x q[7];
}
else {
x q[0];
x q[1];
x q[2];
x q[6];
}
}
else {
if (c[7]) {
x q[3];
x q[4];
x q[5];
x q[8];
}
else {
x q[3];
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[0];
x q[1];
x q[2];
x q[7];
}
else {
x q[3];
x q[4];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[0];
x q[1];
x q[2];
x q[8];
}
else {
x q[0];
x q[1];
x q[2];
}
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
if (c[7]) {
x q[4];
x q[6];
x q[8];
}
else {
x q[4];
x q[6];
}
}
else {
if (c[7]) {
x q[4];
x q[6];
x q[7];
}
else {
x q[4];
x q[6];
x q[7];
x q[8];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[4];
x q[7];
}
else {
x q[4];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[4];
x q[8];
}
else {
x q[4];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[4];
x q[5];
x q[7];
}
else {
x q[4];
x q[5];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[4];
x q[5];
x q[8];
}
else {
x q[4];
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[4];
x q[5];
x q[6];
x q[8];
}
else {
x q[4];
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[4];
x q[5];
x q[6];
x q[7];
}
else {
x q[0];
x q[1];
x q[2];
x q[3];
}
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[5];
x q[7];
}
else {
x q[5];
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[5];
x q[8];
}
else {
x q[5];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[5];
x q[6];
x q[8];
}
else {
x q[5];
x q[6];
}
}
else {
if (c[7]) {
x q[5];
x q[6];
x q[7];
}
else {
x q[5];
x q[6];
x q[7];
x q[8];
}
}
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
x q[6];
x q[8];
}
else {
x q[6];
}
}
else {
if (c[7]) {
x q[6];
x q[7];
}
else {
x q[6];
x q[7];
x q[8];
}
}
}
else {
if (c[6]) {
if (c[7]) {
x q[7];
}
else {
x q[7];
x q[8];
}
}
else {
if (c[7]) {
x q[8];
}
}
}
}
}
}
}
}
forget;
