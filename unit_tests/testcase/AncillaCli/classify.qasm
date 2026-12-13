OPENQASM 2.0;
include "qelib1.inc";
qreg data[1];
qreg anc[3];
cx anc[1],data[0];
x anc[2];
