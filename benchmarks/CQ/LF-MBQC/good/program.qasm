OPENQASM 3;
include "stdgates.inc";
qubit[3] q;
bit[2] c;
bit a0;
bit b0;
bit a1;
bit b1;
bit a2;
bit b2;

SET a0, 0;
SET b0, 0;
h q[2];
cz q[1], q[2];
h q[1];
c[0] = measure q[1];
if (c[0]) {
x q[1];
}
swap q[1], q[2];
XOR c[0], b0, a1;
COPY a0, b1;
h q[2];
cz q[1], q[2];
if (a1) { tdg q[1]; } else { t q[1]; }
h q[1];
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
swap q[1], q[2];
XOR c[1], b1, a2;
COPY a1, b2;
if (a2) { x q[1]; }
if (b2) { z q[1]; }
forget;
