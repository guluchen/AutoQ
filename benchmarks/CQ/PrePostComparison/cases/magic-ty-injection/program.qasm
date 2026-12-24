OPENQASM 3;
include "stdgates.inc";
qubit[3] q;
bit[5] c;
sdg q[1];
h q[1];
t q[1];
h q[1];
s q[1];
sdg q[0];
cx q[1], q[0];
s q[0];
s q[1];
h q[1];
c[4] = measure q[1];
if (c[4]) {
x q[1];
}
if (c[4]) {
SET c[3], 1;
}
else {
SET c[3], 0;
}
SET c[4], 0;
if (!c[3]) {
sdg q[0];
h q[0];
s q[0];
h q[0];
s q[0];
}
SET c[3], 0;
