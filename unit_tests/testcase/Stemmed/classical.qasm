OPENQASM 3;
qubit[1] q;
bit[6] c;

COPY c[0], c[2];
AND c[1], c[2];
SET c[3], 0;
OR c[0], c[3];
OR c[1], c[3];
SET c[4], 1;
XOR c[2], c[3], c[4];
XOR c[0], c[1], c[0], c[5];
NOT c[5];
if (c[4]) { x q[0]; }
