OPENQASM 3;
include "stdgates.inc";
qubit[9] q;
bit[47] c;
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
SET c[10], 0;
SET c[11], 0;
SET c[12], 0;
SET c[13], 0;
SET c[14], 0;
SET c[15], 0;
h q[0];
t q[1];
t q[2];
h q[3];
cx q[1], q[3];
s q[1];
h q[3];
s q[4];
s q[5];
h q[6];
cx q[6], q[4];
h q[4];
h q[6];
cx q[6], q[3];
x q[3];
s q[6];
x q[7];
cx q[7], q[5];
x q[5];
x q[7];
t q[8];
cx q[2], q[8];
t q[2];
cx q[2], q[5];
t q[2];
x q[5];
h q[8];
cx q[4], q[8];
h q[4];
x q[8];
c[16] = measure q[6];
if (c[16]) {
SET c[4], 1;
}
else {
SET c[4], 0;
}
SET c[16], 0;
c[17] = measure q[6];
if (c[17]) {
x q[6];
}
SET c[17], 0;
c[18] = measure q[6];
if (c[18]) {
x q[6];
}
SET c[18], 0;
x q[6];
cx q[6], q[0];
s q[0];
cx q[0], q[7];
t q[0];
cx q[0], q[8];
h q[6];
s q[7];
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
c[21] = measure q[0];
if (c[21]) {
x q[0];
}
SET c[21], 0;
t q[0];
c[22] = measure q[8];
if (c[22]) {
SET c[10], 1;
}
else {
SET c[10], 0;
}
SET c[22], 0;
c[23] = measure q[8];
if (c[23]) {
x q[8];
}
SET c[23], 0;
c[24] = measure q[8];
if (c[24]) {
x q[8];
}
SET c[24], 0;
x q[8];
cx q[8], q[0];
x q[0];
cx q[6], q[0];
s q[0];
cx q[0], q[5];
c[25] = measure q[0];
if (c[25]) {
SET c[6], 1;
}
else {
SET c[6], 0;
}
SET c[25], 0;
c[26] = measure q[0];
if (c[26]) {
x q[0];
}
SET c[26], 0;
c[27] = measure q[0];
if (c[27]) {
x q[0];
}
SET c[27], 0;
s q[0];
t q[0];
cx q[1], q[0];
h q[0];
cx q[0], q[2];
x q[1];
c[28] = measure q[2];
if (c[28]) {
SET c[1], 1;
}
else {
SET c[1], 0;
}
SET c[28], 0;
c[29] = measure q[2];
if (c[29]) {
x q[2];
}
SET c[29], 0;
c[30] = measure q[2];
if (c[30]) {
x q[2];
}
SET c[30], 0;
x q[2];
cx q[4], q[1];
c[31] = measure q[5];
if (c[31]) {
x q[5];
}
if (c[31]) {
SET c[8], 1;
}
else {
SET c[8], 0;
}
SET c[31], 0;
t q[6];
cx q[7], q[6];
c[32] = measure q[6];
if (c[32]) {
x q[6];
}
if (c[32]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[32], 0;
c[33] = measure q[7];
if (c[33]) {
x q[7];
}
if (c[33]) {
SET c[2], 1;
}
else {
SET c[2], 0;
}
SET c[33], 0;
x q[8];
t q[8];
c[34] = measure q[8];
if (c[34]) {
x q[8];
}
if (c[34]) {
SET c[11], 1;
}
else {
SET c[11], 0;
}
SET c[34], 0;
c[35] = measure q[4];
if (c[35]) {
x q[4];
}
if (c[35]) {
SET c[12], 1;
}
else {
SET c[12], 0;
}
SET c[35], 0;
c[36] = measure q[1];
if (c[36]) {
SET c[14], 1;
}
else {
SET c[14], 0;
}
SET c[36], 0;
c[37] = measure q[1];
if (c[37]) {
x q[1];
}
SET c[37], 0;
c[38] = measure q[1];
if (c[38]) {
x q[1];
}
SET c[38], 0;
x q[1];
cx q[2], q[1];
x q[1];
s q[1];
s q[2];
c[39] = measure q[0];
if (c[39]) {
SET c[15], 1;
}
else {
SET c[15], 0;
}
SET c[39], 0;
c[40] = measure q[0];
if (c[40]) {
x q[0];
}
SET c[40], 0;
c[41] = measure q[0];
if (c[41]) {
x q[0];
}
SET c[41], 0;
s q[0];
s q[0];
cx q[0], q[2];
s q[0];
cx q[0], q[1];
c[42] = measure q[0];
if (c[42]) {
x q[0];
}
if (c[42]) {
SET c[0], 1;
}
else {
SET c[0], 0;
}
SET c[42], 0;
c[43] = measure q[1];
if (c[43]) {
x q[1];
}
if (c[43]) {
SET c[13], 1;
}
else {
SET c[13], 0;
}
SET c[43], 0;
x q[2];
cx q[3], q[2];
c[44] = measure q[2];
if (c[44]) {
x q[2];
}
if (c[44]) {
SET c[7], 1;
}
else {
SET c[7], 0;
}
SET c[44], 0;
c[45] = measure q[3];
if (c[45]) {
x q[3];
}
if (c[45]) {
SET c[9], 1;
}
else {
SET c[9], 0;
}
SET c[45], 0;
if (c[0]) {
SET c[46], 1;
}
else {
if (c[1]) {
if (c[2]) {
if (c[3]) {
if (c[4]) {
if (c[5]) {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[5]) {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
if (c[8]) {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
}
}
else {
SET c[46], 1;
}
}
}
else {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
if (c[7]) {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
else {
SET c[46], 1;
}
}
}
}
}
else {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
if (c[8]) {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (!c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (!c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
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
SET c[46], 1;
}
else {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[5]) {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
if (c[8]) {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
}
else {
if (c[4]) {
if (c[5]) {
if (c[6]) {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
if (c[5]) {
if (c[6]) {
if (c[7]) {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
if (c[3]) {
if (c[4]) {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
}
}
else {
SET c[46], 1;
}
}
}
else {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
if (c[7]) {
if (c[8]) {
SET c[46], 1;
}
else {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
if (c[4]) {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
SET c[46], 1;
}
else {
if (c[8]) {
if (c[9]) {
SET c[46], 1;
}
else {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
}
else {
SET c[46], 1;
}
}
}
}
}
else {
if (c[5]) {
SET c[46], 1;
}
else {
if (c[6]) {
SET c[46], 1;
}
else {
if (c[7]) {
if (c[8]) {
if (c[9]) {
if (c[11]) {
SET c[46], 1;
}
else {
if (c[12]) {
if (c[13]) {
if (c[14]) {
SET c[46], 1;
}
else {
if (c[15]) {
SET c[46], 1;
}
}
}
else {
SET c[46], 1;
}
}
else {
if (c[13]) {
if (c[14]) {
if (c[15]) {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
}
else {
SET c[46], 1;
}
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
SET c[7], 0;
SET c[8], 0;
SET c[9], 0;
SET c[10], 0;
SET c[11], 0;
SET c[12], 0;
SET c[13], 0;
SET c[14], 0;
SET c[15], 0;
if (c[46]) {
x q[0];
}
SET c[46], 0;
