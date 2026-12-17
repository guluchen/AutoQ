OPENQASM 3;
include "stdgates.inc";
qubit[2] q;
bit[2] c;
h q[0];
c[0] = measure q[0];
if (c[0]) {
x q[0];
}
if (c[0]) {
sdg q[1];
}
h q[1];
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
