OPENQASM 3;
include "stdgates.inc";
qubit[6] q;
bit[2] c;
bit[3] prefix;
bit ge1;
bit t2;
bit ge2;
bit t3;
bit ge3;
bit use_prefix;

cx q[0], q[4];
cx q[1], q[4];
cx q[1], q[5];
cx q[2], q[5];
c[0] = measure q[4];
if (c[0]) {
x q[4];
}
c[1] = measure q[5];
if (c[1]) {
x q[5];
}
SET prefix[0], 0;
COPY c[0], prefix[1];
XOR prefix[1], c[1], prefix[2];
SET ge1, 0;
SET ge2, 0;
SET ge3, 0;
COPY prefix[1], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[1], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[1], ge1;
COPY prefix[2], t3;
AND ge2, t3;
OR t3, ge3;
COPY prefix[2], t2;
AND ge1, t2;
OR t2, ge2;
OR prefix[2], ge1;
COPY ge3, use_prefix;
NOT use_prefix;
if (use_prefix) {
if (prefix[0]) { x q[0]; }
if (prefix[1]) { x q[1]; }
if (prefix[2]) { x q[2]; }
} else {
if (!prefix[0]) { x q[0]; }
if (!prefix[1]) { x q[1]; }
if (!prefix[2]) { x q[2]; }
}
forget;
