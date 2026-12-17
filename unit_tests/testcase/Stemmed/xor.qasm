OPENQASM 3;
qubit[1] q;
bit[2] c;
bit p;

XOR c[0], p;
if (p) { x q[0]; }
XOR c[1], p;
if (p) { x q[0]; }
