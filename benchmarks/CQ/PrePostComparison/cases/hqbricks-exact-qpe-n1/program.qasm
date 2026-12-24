OPENQASM 3;
include "stdgates.inc";
qubit[3] q;
bit[4] c;
h q[1];
cz q[1], q[0];
h q[1];
c[1] = measure q[1];
if (c[1]) {
x q[1];
}
c[2] = measure q[0];
if (c[2]) {
x q[0];
}
SET c[2], 0;
if (c[0]) {
if (!c[1]) {
SET c[3], 1;
}
}
else {
if (c[1]) {
SET c[3], 1;
}
}
SET c[1], 0;
if (c[3]) {
x q[0];
}
SET c[3], 0;
