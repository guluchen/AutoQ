OPENQASM 3.0;
include "stdgates.inc";
qubit[5] q;
for int i in [1:2] {
    h q[0];
    cx q[0], q[3];
    t q[0];
    cx q[0], q[3];
}
