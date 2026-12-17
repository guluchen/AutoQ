OPENQASM 3;
include "stdgates.inc";
qubit[1] q;
bit c;

h q[0];
c = measure q[0];
x q[0];
if (c) { x q[0]; }
else { x q[0]; h q[0]; }
