OPENQASM 3;
include "stdgates.inc";
qubit[4] q;
bit[3] c;
bit bad;

h q[2];
c[0] = measure q[2];
if (c[0]) {
x q[2];
}
if (c[0]) {
sdg q[1];
}
h q[1];
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
if (c[0]) {
tdg q[0];
}
if (c[1]) {
sdg q[0];
}
h q[0];
c[2] = measure q[0];
if (c[2]) {
x q[0];
}
SET bad, 0;
if (!c[0]) {
SET bad, 1;
}
if (!c[1]) {
SET bad, 1;
}
if (c[2]) {
SET bad, 1;
}
if (bad) { x q[3]; }
forget;
