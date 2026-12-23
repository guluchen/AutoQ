"""Run one phase-sensitive QCEC or Quokka# case and stream completed legs."""

from copy import deepcopy
from decimal import Decimal
import json
from math import ceil
import os
from pathlib import Path
from time import perf_counter
import sys


def emit(kind, **record):
    print(kind, json.dumps(record), flush=True)


def qcec_checks(qasm, targets, bases, started, clean=()):
    from mqt import qcec
    from qiskit import QuantumCircuit, qasm2

    emit("BENCH_PHASE", phase="parse")
    text = Path(qasm).read_text()
    if 'include "qelib1.inc"' not in text:
        # AutoQ fixtures can use the standard gates without an explicit include.
        text = text.replace("OPENQASM 2.0;", 'OPENQASM 2.0;\ninclude "qelib1.inc";', 1)
    source = qasm2.loads(text, custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    def check(target, basis, wrapper):
        emit("BENCH_PHASE", phase="equivalence", target=target, basis=basis)
        check_start = perf_counter()
        comparison = wrapper.compose(source).compose(wrapper)
        result = qcec.verify(source, comparison, parallel=False)
        status = result.equivalence.name
        outcome = {"equivalent": True, "not_equivalent": False,
                   "equivalent_up_to_global_phase": False}.get(status)
        emit("BENCH_LEG", target=target, basis=basis, **{"pass": outcome},
             qcec_equivalence=status, preprocessing_s=result.preprocessing_time,
             check_s=result.check_time, leg_s=perf_counter() - check_start,
             elapsed_s=perf_counter() - started)

    if clean:
        # Reflection about the all-zero clean subspace tests its invariance.
        reflection = QuantumCircuit(source.num_qubits)
        reflection.x(clean)
        if len(clean) == 1:
            reflection.z(clean[0])
        else:
            reflection.h(clean[-1])
            reflection.mcx(clean[:-1], clean[-1])
            reflection.h(clean[-1])
        reflection.x(clean)
        check("clean", "Z", reflection)

    for target, index in targets:
        assert index == source.find_bit(next(r for r in source.qregs if r.name == target.split("[")[0])[
            int(target.split("[")[1][:-1])]).index
        for basis in bases:
            wrapper = QuantumCircuit(source.num_qubits)
            if clean:
                # The Pauli is applied only when all clean wires are zero.
                wrapper.x(clean)
                if basis == "Z":
                    wrapper.h(index)
                wrapper.mcx(clean, index)
                if basis == "Z":
                    wrapper.h(index)
                wrapper.x(clean)
            else:
                getattr(wrapper, basis.lower())(index)
            check(target, basis, wrapper)


def quokka_checks(qasm, targets, bases, started, solver, timeout, clean=()):
    scratch = Path(os.environ["TMPDIR"])
    config = scratch / "quokka.json"
    (scratch / "gpmc").symlink_to(solver)
    config.write_text(json.dumps({
        "DEBUG": False, "TIMEOUT": ceil(float(timeout)), "ToolInvocation": "./gpmc -mode=1",
        "GetResult": r"exact.double.prec-sci.(.+?)\\nc s", "FPE": 1e-12, "Precision": 50,
    }))
    os.environ["QUOKKA_CONFIG"] = str(config)
    import quokka_sharp as quokka
    import quokka_sharp.sim as sim

    emit("BENCH_PHASE", phase="parse")
    source = quokka.encoding.QASMparser(qasm, translate_ccx=False)
    wmc = sim.WMC
    wmc_times = []

    def measured_wmc(*args, **kwargs):
        before = perf_counter()
        result = wmc(*args, **kwargs)
        wmc_times.append(perf_counter() - before)
        return result

    sim.WMC = measured_wmc
    for target, index in targets:
        for basis in bases:
            wmc_times.clear()
            emit("BENCH_PHASE", phase="encode", target=target, basis=basis)
            before = perf_counter()
            circuit = deepcopy(source)
            if basis == "X":
                circuit.add_h_ancilla(index)
            formula = quokka.encoding.QASM2CNF(circuit, computational_basis=True)
            conditions = {wire: 0 for wire in (*clean, index)}
            formula.precondition(conditions)
            formula.postcondition(conditions)
            encoded = perf_counter()
            emit("BENCH_PHASE", phase="weighted_model_counting", target=target, basis=basis)
            probability = quokka.Simulate(formula, cnf_file_root=os.environ["TMPDIR"])
            passed = abs(probability - 1) < Decimal("1e-12") if not isinstance(probability, str) else None
            emit("BENCH_LEG", target=target, basis=basis, **{"pass": passed},
                 probability=str(probability), encoding_s=encoded - before,
                 solver_s=sum(wmc_times), solver_calls=len(wmc_times),
                 leg_s=perf_counter() - before, elapsed_s=perf_counter() - started)
            if probability == "TIMEOUT":
                return


if __name__ == "__main__":
    start = perf_counter()
    backend, qasm, target_pairs, property_name, gpmc, timeout, *clean_arg = sys.argv[1:]
    clean = json.loads(clean_arg[0]) if clean_arg else []
    pairs = json.loads(target_pairs)
    checks = ["Z"] if property_name == "clean" else ["Z", "X"]
    if backend == "qcec":
        qcec_checks(qasm, pairs, checks, start, clean)
    else:
        quokka_checks(qasm, pairs, checks, start, gpmc, timeout, clean)
