OPENQASM 3.0;
include "stdgates.inc";
qubit[1] clean; qubit[2] work;
cx clean[0], work[0];
