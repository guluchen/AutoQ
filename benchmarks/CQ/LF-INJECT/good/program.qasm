OPENQASM 3;
include "stdgates.inc";
qubit[3] q;
bit[1] c;

h q[2];
t q[2];
cx q[1], q[2];
c[0] = measure q[2];
if (c[0]) {
x q[2];
}
NOT c[0];
if (!c[0]) {
s q[1];
}
forget;
