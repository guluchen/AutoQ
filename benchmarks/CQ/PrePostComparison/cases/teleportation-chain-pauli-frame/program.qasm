OPENQASM 3;
include "stdgates.inc";
qubit[22] q;
bit[47] c;
SET c[3], 0;
SET c[4], 0;
SET c[7], 0;
SET c[8], 0;
h q[1];
cx q[1], q[2];
cx q[0], q[1];
h q[0];
c[9] = measure q[0];
if (c[9]) {
x q[0];
}
if (c[9]) {
SET c[7], 1;
}
else {
SET c[7], 0;
}
SET c[9], 0;
c[10] = measure q[1];
if (c[10]) {
x q[1];
}
if (c[10]) {
SET c[8], 1;
}
else {
SET c[8], 0;
}
SET c[10], 0;
if (c[7]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[7], 0;
if (c[8]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[8], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[11], 0;
SET c[12], 0;
h q[3];
cx q[3], q[4];
cx q[2], q[3];
h q[2];
c[13] = measure q[2];
if (c[13]) {
x q[2];
}
if (c[13]) {
SET c[11], 1;
}
else {
SET c[11], 0;
}
SET c[13], 0;
c[14] = measure q[3];
if (c[14]) {
x q[3];
}
if (c[14]) {
SET c[12], 1;
}
else {
SET c[12], 0;
}
SET c[14], 0;
if (c[11]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[11], 0;
if (c[12]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[12], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[15], 0;
SET c[16], 0;
h q[5];
cx q[5], q[6];
cx q[4], q[5];
h q[4];
c[17] = measure q[4];
if (c[17]) {
x q[4];
}
if (c[17]) {
SET c[15], 1;
}
else {
SET c[15], 0;
}
SET c[17], 0;
c[18] = measure q[5];
if (c[18]) {
x q[5];
}
if (c[18]) {
SET c[16], 1;
}
else {
SET c[16], 0;
}
SET c[18], 0;
if (c[15]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[15], 0;
if (c[16]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[16], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[19], 0;
SET c[20], 0;
h q[7];
cx q[7], q[8];
cx q[6], q[7];
h q[6];
c[21] = measure q[6];
if (c[21]) {
x q[6];
}
if (c[21]) {
SET c[19], 1;
}
else {
SET c[19], 0;
}
SET c[21], 0;
c[22] = measure q[7];
if (c[22]) {
x q[7];
}
if (c[22]) {
SET c[20], 1;
}
else {
SET c[20], 0;
}
SET c[22], 0;
if (c[19]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[19], 0;
if (c[20]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[20], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[23], 0;
SET c[24], 0;
h q[9];
cx q[9], q[10];
cx q[8], q[9];
h q[8];
c[25] = measure q[8];
if (c[25]) {
x q[8];
}
if (c[25]) {
SET c[23], 1;
}
else {
SET c[23], 0;
}
SET c[25], 0;
c[26] = measure q[9];
if (c[26]) {
x q[9];
}
if (c[26]) {
SET c[24], 1;
}
else {
SET c[24], 0;
}
SET c[26], 0;
if (c[23]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[23], 0;
if (c[24]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[24], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[27], 0;
SET c[28], 0;
h q[11];
cx q[11], q[12];
cx q[10], q[11];
h q[10];
c[29] = measure q[10];
if (c[29]) {
x q[10];
}
if (c[29]) {
SET c[27], 1;
}
else {
SET c[27], 0;
}
SET c[29], 0;
c[30] = measure q[11];
if (c[30]) {
x q[11];
}
if (c[30]) {
SET c[28], 1;
}
else {
SET c[28], 0;
}
SET c[30], 0;
if (c[27]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[27], 0;
if (c[28]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[28], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[31], 0;
SET c[32], 0;
h q[13];
cx q[13], q[14];
cx q[12], q[13];
h q[12];
c[33] = measure q[12];
if (c[33]) {
x q[12];
}
if (c[33]) {
SET c[31], 1;
}
else {
SET c[31], 0;
}
SET c[33], 0;
c[34] = measure q[13];
if (c[34]) {
x q[13];
}
if (c[34]) {
SET c[32], 1;
}
else {
SET c[32], 0;
}
SET c[34], 0;
if (c[31]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[31], 0;
if (c[32]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[32], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[35], 0;
SET c[36], 0;
h q[15];
cx q[15], q[16];
cx q[14], q[15];
h q[14];
c[37] = measure q[14];
if (c[37]) {
x q[14];
}
if (c[37]) {
SET c[35], 1;
}
else {
SET c[35], 0;
}
SET c[37], 0;
c[38] = measure q[15];
if (c[38]) {
x q[15];
}
if (c[38]) {
SET c[36], 1;
}
else {
SET c[36], 0;
}
SET c[38], 0;
if (c[35]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[35], 0;
if (c[36]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[36], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[39], 0;
SET c[40], 0;
h q[17];
cx q[17], q[18];
cx q[16], q[17];
h q[16];
c[41] = measure q[16];
if (c[41]) {
x q[16];
}
if (c[41]) {
SET c[39], 1;
}
else {
SET c[39], 0;
}
SET c[41], 0;
c[42] = measure q[17];
if (c[42]) {
x q[17];
}
if (c[42]) {
SET c[40], 1;
}
else {
SET c[40], 0;
}
SET c[42], 0;
if (c[39]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[39], 0;
if (c[40]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[40], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[43], 0;
SET c[44], 0;
h q[19];
cx q[19], q[20];
cx q[18], q[19];
h q[18];
c[45] = measure q[18];
if (c[45]) {
x q[18];
}
if (c[45]) {
SET c[43], 1;
}
else {
SET c[43], 0;
}
SET c[45], 0;
c[46] = measure q[19];
if (c[46]) {
x q[19];
}
if (c[46]) {
SET c[44], 1;
}
else {
SET c[44], 0;
}
SET c[46], 0;
if (c[43]) {
SET c[5], 1;
}
else {
SET c[5], 0;
}
SET c[43], 0;
if (c[44]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[44], 0;
if (c[3]) {
if (c[5]) {
SET c[3], 0;
}
else {
SET c[3], 1;
}
}
else {
if (c[5]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
}
SET c[5], 0;
if (c[4]) {
if (c[6]) {
SET c[4], 0;
}
else {
SET c[4], 1;
}
}
else {
if (c[6]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
}
SET c[6], 0;
if (c[3]) {
z q[20];
}
SET c[3], 0;
if (c[4]) {
x q[20];
}
SET c[4], 0;
