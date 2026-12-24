OPENQASM 3;
include "stdgates.inc";
qubit[15] q;
bit[8] c;

h q[0];
h q[1];
h q[2];
h q[3];
h q[4];
h q[5];
h q[6];
h q[7];
cx q[0], q[8];
cx q[1], q[9];
cx q[2], q[10];
cx q[3], q[11];
cx q[4], q[12];
cx q[5], q[13];
cx q[6], q[14];
cx q[1], q[8];
cx q[2], q[9];
cx q[3], q[10];
cx q[4], q[11];
cx q[5], q[12];
cx q[6], q[13];
cx q[7], q[14];
c[0] = measure q[8];
c[1] = measure q[9];
c[2] = measure q[10];
c[3] = measure q[11];
c[4] = measure q[12];
c[5] = measure q[13];
c[6] = measure q[14];
if (c[0]) { x q[1]; }
XOR c[0], c[1], c[7];
if (c[7]) { x q[2]; }
XOR c[0], c[1], c[2], c[7];
if (c[7]) { x q[3]; }
XOR c[0], c[1], c[2], c[3], c[7];
if (c[7]) { x q[4]; }
XOR c[0], c[1], c[2], c[3], c[4], c[7];
if (c[7]) { x q[5]; }
XOR c[0], c[1], c[2], c[3], c[4], c[5], c[7];
if (c[7]) { x q[6]; }
XOR c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7];
if (c[7]) { x q[7]; }
if (c[0]) { x q[8]; }
if (c[1]) { x q[9]; }
if (c[2]) { x q[10]; }
if (c[3]) { x q[11]; }
if (c[4]) { x q[12]; }
if (c[5]) { x q[13]; }
if (c[6]) { x q[14]; }
forget;
