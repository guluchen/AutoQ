OPENQASM 3;
include "stdgates.inc";
qubit[28] q;
bit[13] c;
h q[0];
cx q[0], q[1];
h q[2];
cx q[2], q[3];
h q[4];
cx q[4], q[5];
h q[6];
cx q[6], q[7];
h q[8];
cx q[8], q[9];
h q[10];
cx q[10], q[11];
h q[12];
cx q[12], q[13];
h q[14];
cx q[14], q[15];
h q[16];
cx q[16], q[17];
h q[18];
cx q[18], q[19];
h q[20];
cx q[20], q[21];
h q[22];
cx q[22], q[23];
h q[24];
cx q[24], q[25];
h q[26];
cx q[26], q[27];
cx q[1], q[2];
cx q[3], q[4];
cx q[5], q[6];
cx q[7], q[8];
cx q[9], q[10];
cx q[11], q[12];
cx q[13], q[14];
cx q[15], q[16];
cx q[17], q[18];
cx q[19], q[20];
cx q[21], q[22];
cx q[23], q[24];
cx q[25], q[26];
c[0] = measure q[2];
if (c[0]) {
x q[2];
}
c[1] = measure q[4];
if (c[1]) {
x q[4];
}
c[2] = measure q[6];
if (c[2]) {
x q[6];
}
c[3] = measure q[8];
if (c[3]) {
x q[8];
}
c[4] = measure q[10];
if (c[4]) {
x q[10];
}
c[5] = measure q[12];
if (c[5]) {
x q[12];
}
c[6] = measure q[14];
if (c[6]) {
x q[14];
}
c[7] = measure q[16];
if (c[7]) {
x q[16];
}
c[8] = measure q[18];
if (c[8]) {
x q[18];
}
c[9] = measure q[20];
if (c[9]) {
x q[20];
}
c[10] = measure q[22];
if (c[10]) {
x q[22];
}
c[11] = measure q[24];
if (c[11]) {
x q[24];
}
c[12] = measure q[26];
if (c[12]) {
x q[26];
}
if (c[0]) {
x q[3];
}
if (c[0]) {
x q[5];
}
if (c[1]) {
x q[5];
}
if (c[0]) {
x q[7];
}
if (c[1]) {
x q[7];
}
if (c[2]) {
x q[7];
}
if (c[0]) {
x q[9];
}
if (c[1]) {
x q[9];
}
if (c[2]) {
x q[9];
}
if (c[3]) {
x q[9];
}
if (c[0]) {
x q[11];
}
if (c[1]) {
x q[11];
}
if (c[2]) {
x q[11];
}
if (c[3]) {
x q[11];
}
if (c[4]) {
x q[11];
}
if (c[0]) {
x q[13];
}
if (c[1]) {
x q[13];
}
if (c[2]) {
x q[13];
}
if (c[3]) {
x q[13];
}
if (c[4]) {
x q[13];
}
if (c[5]) {
x q[13];
}
if (c[0]) {
x q[15];
}
if (c[1]) {
x q[15];
}
if (c[2]) {
x q[15];
}
if (c[3]) {
x q[15];
}
if (c[4]) {
x q[15];
}
if (c[5]) {
x q[15];
}
if (c[6]) {
x q[15];
}
if (c[0]) {
x q[17];
}
if (c[1]) {
x q[17];
}
if (c[2]) {
x q[17];
}
if (c[3]) {
x q[17];
}
if (c[4]) {
x q[17];
}
if (c[5]) {
x q[17];
}
if (c[6]) {
x q[17];
}
if (c[7]) {
x q[17];
}
if (c[0]) {
x q[19];
}
if (c[1]) {
x q[19];
}
if (c[2]) {
x q[19];
}
if (c[3]) {
x q[19];
}
if (c[4]) {
x q[19];
}
if (c[5]) {
x q[19];
}
if (c[6]) {
x q[19];
}
if (c[7]) {
x q[19];
}
if (c[8]) {
x q[19];
}
if (c[0]) {
x q[21];
}
if (c[1]) {
x q[21];
}
if (c[2]) {
x q[21];
}
if (c[3]) {
x q[21];
}
if (c[4]) {
x q[21];
}
if (c[5]) {
x q[21];
}
if (c[6]) {
x q[21];
}
if (c[7]) {
x q[21];
}
if (c[8]) {
x q[21];
}
if (c[9]) {
x q[21];
}
if (c[0]) {
x q[23];
}
if (c[1]) {
x q[23];
}
if (c[2]) {
x q[23];
}
if (c[3]) {
x q[23];
}
if (c[4]) {
x q[23];
}
if (c[5]) {
x q[23];
}
if (c[6]) {
x q[23];
}
if (c[7]) {
x q[23];
}
if (c[8]) {
x q[23];
}
if (c[9]) {
x q[23];
}
if (c[10]) {
x q[23];
}
if (c[0]) {
x q[25];
}
if (c[1]) {
x q[25];
}
if (c[2]) {
x q[25];
}
if (c[3]) {
x q[25];
}
if (c[4]) {
x q[25];
}
if (c[5]) {
x q[25];
}
if (c[6]) {
x q[25];
}
if (c[7]) {
x q[25];
}
if (c[8]) {
x q[25];
}
if (c[9]) {
x q[25];
}
if (c[10]) {
x q[25];
}
if (c[11]) {
x q[25];
}
if (c[0]) {
x q[27];
}
if (c[1]) {
x q[27];
}
if (c[2]) {
x q[27];
}
if (c[3]) {
x q[27];
}
if (c[4]) {
x q[27];
}
if (c[5]) {
x q[27];
}
if (c[6]) {
x q[27];
}
if (c[7]) {
x q[27];
}
if (c[8]) {
x q[27];
}
if (c[9]) {
x q[27];
}
if (c[10]) {
x q[27];
}
if (c[11]) {
x q[27];
}
if (c[12]) {
x q[27];
}
cx q[1], q[2];
cx q[3], q[4];
cx q[5], q[6];
cx q[7], q[8];
cx q[9], q[10];
cx q[11], q[12];
cx q[13], q[14];
cx q[15], q[16];
cx q[17], q[18];
cx q[19], q[20];
cx q[21], q[22];
cx q[23], q[24];
cx q[25], q[26];
forget;
