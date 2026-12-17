OPENQASM 3;
include "stdgates.inc";
qubit[1] q;
bit c;

if (c) { x q[0]; }
else { h q[0]; }
