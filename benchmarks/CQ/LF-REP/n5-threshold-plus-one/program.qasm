OPENQASM 3;
include "stdgates.inc";
qubit[10] q;
bit[4] c;
bit[5] prefix;
bit ge1;
bit t2;
bit ge2;
bit t3;
bit ge3;
bit t4;
bit ge4;
bit use_prefix;

cx q[0], q[6];
cx q[1], q[6];
cx q[1], q[7];
cx q[2], q[7];
cx q[2], q[8];
cx q[3], q[8];
cx q[3], q[9];
cx q[4], q[9];
c[0] = measure q[6];
if (c[0]) {
x q[6];
}
c[1] = measure q[7];
if (c[1]) {
x q[7];
}
c[2] = measure q[8];
if (c[2]) {
x q[8];
}
c[3] = measure q[9];
if (c[3]) {
x q[9];
}
SET prefix[0], 0;
COPY c[0], prefix[1];
XOR prefix[1], c[1], prefix[2];
XOR prefix[2], c[2], prefix[3];
XOR prefix[3], c[3], prefix[4];
SET ge1, 0;
SET ge2, 0;
SET ge3, 0;
SET ge4, 0;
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
COPY ge4, use_prefix;
NOT use_prefix;
if (use_prefix) {
if (prefix[0]) { x q[0]; }
if (prefix[1]) { x q[1]; }
if (prefix[2]) { x q[2]; }
if (prefix[3]) { x q[3]; }
if (prefix[4]) { x q[4]; }
} else {
if (!prefix[0]) { x q[0]; }
if (!prefix[1]) { x q[1]; }
if (!prefix[2]) { x q[2]; }
if (!prefix[3]) { x q[3]; }
if (!prefix[4]) { x q[4]; }
}
forget;
