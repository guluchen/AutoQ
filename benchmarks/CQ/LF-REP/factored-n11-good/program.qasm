OPENQASM 3;
include "stdgates.inc";
qubit[22] q;
bit[10] c;
bit[11] prefix;
bit ge1;
bit t2;
bit ge2;
bit t3;
bit ge3;
bit t4;
bit ge4;
bit t5;
bit ge5;
bit t6;
bit ge6;
bit use_prefix;

cx q[0], q[12];
cx q[1], q[12];
cx q[1], q[13];
cx q[2], q[13];
cx q[2], q[14];
cx q[3], q[14];
cx q[3], q[15];
cx q[4], q[15];
cx q[4], q[16];
cx q[5], q[16];
cx q[5], q[17];
cx q[6], q[17];
cx q[6], q[18];
cx q[7], q[18];
cx q[7], q[19];
cx q[8], q[19];
cx q[8], q[20];
cx q[9], q[20];
cx q[9], q[21];
cx q[10], q[21];
c[0] = measure q[12];
if (c[0]) {
x q[12];
}
c[1] = measure q[13];
if (c[1]) {
x q[13];
}
c[2] = measure q[14];
if (c[2]) {
x q[14];
}
c[3] = measure q[15];
if (c[3]) {
x q[15];
}
c[4] = measure q[16];
if (c[4]) {
x q[16];
}
c[5] = measure q[17];
if (c[5]) {
x q[17];
}
c[6] = measure q[18];
if (c[6]) {
x q[18];
}
c[7] = measure q[19];
if (c[7]) {
x q[19];
}
c[8] = measure q[20];
if (c[8]) {
x q[20];
}
c[9] = measure q[21];
if (c[9]) {
x q[21];
}
SET prefix[0], 0;
COPY c[0], prefix[1];
XOR prefix[1], c[1], prefix[2];
XOR prefix[2], c[2], prefix[3];
XOR prefix[3], c[3], prefix[4];
XOR prefix[4], c[4], prefix[5];
XOR prefix[5], c[5], prefix[6];
XOR prefix[6], c[6], prefix[7];
XOR prefix[7], c[7], prefix[8];
XOR prefix[8], c[8], prefix[9];
XOR prefix[9], c[9], prefix[10];
SET ge1, 0;
SET ge2, 0;
SET ge3, 0;
SET ge4, 0;
SET ge5, 0;
SET ge6, 0;
COPY prefix[1], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[1], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[1], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[1], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[1], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[1], ge1;
COPY prefix[2], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[2], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[2], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[2], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[2], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[2], ge1;
COPY prefix[3], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[3], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[3], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[3], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[3], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[3], ge1;
COPY prefix[4], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[4], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[4], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[4], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[4], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[4], ge1;
COPY prefix[5], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[5], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[5], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[5], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[5], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[5], ge1;
COPY prefix[6], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[6], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[6], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[6], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[6], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[6], ge1;
COPY prefix[7], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[7], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[7], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[7], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[7], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[7], ge1;
COPY prefix[8], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[8], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[8], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[8], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[8], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[8], ge1;
COPY prefix[9], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[9], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[9], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[9], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[9], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[9], ge1;
COPY prefix[10], t6;
AND ge5, t6;
OR t6, ge6;
COPY prefix[10], t5;
AND ge4, t5;
OR t5, ge5;
COPY prefix[10], t4;
AND ge3, t4;
OR t4, ge4;
COPY prefix[10], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[10], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[10], ge1;
COPY ge6, use_prefix;
NOT use_prefix;
if (use_prefix) {
if (prefix[0]) { x q[0]; }
if (prefix[1]) { x q[1]; }
if (prefix[2]) { x q[2]; }
if (prefix[3]) { x q[3]; }
if (prefix[4]) { x q[4]; }
if (prefix[5]) { x q[5]; }
if (prefix[6]) { x q[6]; }
if (prefix[7]) { x q[7]; }
if (prefix[8]) { x q[8]; }
if (prefix[9]) { x q[9]; }
if (prefix[10]) { x q[10]; }
} else {
if (!prefix[0]) { x q[0]; }
if (!prefix[1]) { x q[1]; }
if (!prefix[2]) { x q[2]; }
if (!prefix[3]) { x q[3]; }
if (!prefix[4]) { x q[4]; }
if (!prefix[5]) { x q[5]; }
if (!prefix[6]) { x q[6]; }
if (!prefix[7]) { x q[7]; }
if (!prefix[8]) { x q[8]; }
if (!prefix[9]) { x q[9]; }
if (!prefix[10]) { x q[10]; }
}
forget;
