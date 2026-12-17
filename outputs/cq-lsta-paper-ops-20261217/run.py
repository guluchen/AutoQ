"""Run the 44 archived loop-free cases with paper instructions and single-root specs."""
import csv
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import subprocess
import time

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("archived_recipes", HERE.parent / "cq-lsta-smoke-20261217" / "run.py")
old = module_from_spec(spec)
spec.loader.exec_module(old)
gate, cond, bell, mreset, teleport = old.gate, old.cond, old.bell, old.mreset, old.teleport
ROWS = []
PHASES = ("pre_file", "post_file", "pre", "post", "before_inclusion")
DIMENSIONS = ("states", "transitions")


def archived_cases():
    cases = []

    def record(family, variant, n, width, initial, program, target, expected, note):
        cases.append(dict(family=family, variant=variant, n=n, width=width, initial=initial,
                          program=program, target=target, expected=expected, note=note))

    old.run = record
    for build in (old.ghz, old.rep, old.lrcx, old.mbqc, old.boolean, old.inject, old.swap,
                  old.flag, old.qft, old.w_state, old.controls):
        build()
    return cases


def single_root_pre(n, width, initial):
    padded = [(store + (0,) * (width - len(store)), state) for store, state in initial]
    raw = old.slsta(n, padded)
    lines = raw.splitlines()
    root_line = next(i for i, line in enumerate(lines) if line.startswith("Root States "))
    roots = lines[root_line].split()[2:]
    if len(roots) == 1:
        return raw
    assert width > 0 and len(roots) <= 64
    masks = {root: 1 << i for i, root in enumerate(roots)}
    lines[root_line] = "Root States input"
    for i in range(root_line + 2, len(lines)):
        label, source = lines[i].split(" -> ")
        if source in masks:
            lines[i] = re.sub(r",1\]", f",{masks[source]}]", label) + " -> input"
    return "\n".join(lines) + "\n"


def quantum_post(n, targets, allow_zero=False):
    assert targets and len(targets) <= 2
    if len(targets) == 1 and not allow_zero:
        return old.slsta(n, [((), targets[0])])
    # A symbolic scalar permits the null projection of the same target ray.
    # When there are two disjoint witness sectors, a*b=0 chooses at most one.
    amplitudes = {}
    for variable, target in zip(("a", "b"), targets):
        for state, coefficient in target.items():
            if not coefficient:
                continue
            assert state not in amplitudes
            amplitudes[state] = variable if coefficient == 1 else f"({coefficient})*{variable}"
    raw = old.slsta(n, [((), amplitudes)])
    constants, body = raw.split("Root States ", 1)
    definitions = dict(line.split(" := ", 1) for line in constants.splitlines() if " := " in line)
    body = re.sub(r"(?m)^\[(a\d+),", lambda match: f"[{definitions[match[1]]},", body)
    return "Root States " + body + ("Constraints\na * b = 0\n" if len(targets) == 2 else "")


def sole_target(case):
    return next(state for _, state in case["target"] if state)


def expected_classical_witness(store, witness):
    p = ["SET bad, 0;"]
    for bit, expected in enumerate(store):
        p += cond(bit, ["SET bad, 1;"], negative=bool(expected))
    return p + [f"if (bad) {{ {gate('x', witness)} }}"]


def revised(case, pre_builder=single_root_pre, post_builder=quantum_post):
    family, variant, n, width, initial, p = (case[k] for k in
                                              ("family", "variant", "n", "width", "initial", "program"))
    good = case["expected"] == "OK"
    registers = []
    targets = [sole_target(case)]
    allow_zero = False
    note = case["note"]
    if family == "LF-GHZ":
        k = n // 2
        links = [gate("cx", 2*j-1, 2*j) for j in range(1, k)]
        p = [s for j in range(k) for s in bell(2*j, 2*j+1)] + links
        p += [s for j in range(1, k) for s in mreset(2*j, j-1)]
        for j in range(1, k):
            if j > 1:
                p += [f"XOR c[{j-2}], c[{j-1}];"]
            if good or j != k-1:
                p += cond(j-1, [gate("x", 2*j+1)])
        p += links
        note = "In-place XOR prefix updates, then quantum-only GHZ ray."
    elif family == "LF-REP":
        data = n//2
        threshold = (data+1)//2 + (not good)
        registers = [f"bit[{data}] prefix;", "bit ge1;"]
        for j in range(2, threshold+1):
            registers += [f"bit t{j};", f"bit ge{j};"]
        registers += ["bit use_prefix;"]
        p = [s for j in range(data-1) for s in (gate("cx",j,data+1+j),gate("cx",j+1,data+1+j))]
        p += [s for j in range(data-1) for s in mreset(data+1+j,j)]
        p += ["SET prefix[0], 0;", "COPY c[0], prefix[1];"]
        p += [f"XOR prefix[{j-1}], c[{j-1}], prefix[{j}];" for j in range(2, data)]
        p += [f"SET ge{j}, 0;" for j in range(1, threshold+1)]
        for bit in range(1, data):
            for j in range(threshold, 1, -1):
                p += [f"COPY prefix[{bit}], t{j};", f"AND ge{j-1}, t{j};", f"OR t{j}, ge{j};"]
            p += [f"OR prefix[{bit}], ge1;"]
        p += [f"COPY ge{threshold}, use_prefix;", "NOT use_prefix;", "if (use_prefix) {"]
        p += [f"if (prefix[{j}]) {{ {gate('x',j)} }}" for j in range(data)]
        p += ["} else {"]
        p += [f"if (!prefix[{j}]) {{ {gate('x',j)} }}" for j in range(data)]
        p += ["}"]
        width += data + 2*threshold
        allow_zero = True
        note = "Full syndrome extraction and native Boolean threshold decoder over all light errors."
    elif family == "LF-LRCX":
        p = bell(4,5) + bell(6,7) + [gate("cx",5,6),gate("h",5)] + mreset(5,0) + mreset(6,1)
        p += [gate("cx",1,4)] + mreset(4,2) + [gate("cx",7,3),gate("h",7)] + mreset(7,3)
        p += ["XOR c[1], c[2];"] + cond(2,[gate("x",3)])
        p += (["XOR c[0], c[3];"] if good else []) + cond(3,[gate("z",1)])
    elif family == "LF-MBQC":
        registers = [f"bit {name};" for name in ("a0","b0","a1","b1","a2","b2")]
        width += 6
        entangle = [gate("h",2),gate("cz",1,2)]
        end = lambda i: [gate("h",1),*mreset(1,i),gate("swap",1,2)]
        phase = (["if (a1) { tdg q[1]; } else { t q[1]; }"] if good else [gate("t",1)])
        p = ["SET a0, 0;", "SET b0, 0;"] + entangle + end(0)
        p += ["XOR c[0], b0, a1;", "COPY a0, b1;"] + entangle + phase + end(1)
        p += ["XOR c[1], b1, a2;", "COPY a1, b2;", "if (a2) { x q[1]; }", "if (b2) { z q[1]; }"]
    elif family == "LF-BOOL":
        k = (n-1)//2
        registers = [f"bit[{k}] term;", "bit parity;"]
        width += k+1
        p = [gate("h",i) for i in range(2*k)] + [gate("ccx",i,k+i,2*k) for i in range(k)]
        p += [s for i in range(2*k) for s in mreset(i,i)] + ["SET parity, 0;"]
        for i in range(k if good else k-1):
            p += [f"COPY c[{i}], term[{i}];", f"AND c[{k+i}], term[{i}];", f"XOR term[{i}], parity;"]
        p += [f"if (parity) {{ {gate('x',2*k)} }}"]
    elif family == "LF-INJECT":
        p = [gate("h",2),gate("t",2),gate("cx",1,2)] + mreset(2,0) + ["NOT c[0];"]
        if good:
            p += cond(0,[gate("s",1)],negative=True)
    elif family == "LF-SWAP":
        p = teleport(1,2,3,0) + teleport(1,2,3,2) + ["XOR c[0], c[2];"]
        if good:
            p += ["XOR c[1], c[3];"]
        p += cond(2,[gate("z",1)]) + cond(3,[gate("x",1)])
    elif family in ("LF-FLAG", "LF-QFT"):
        store, _ = next((store, state) for store,state in case["target"] if state)
        p = p + expected_classical_witness(store, n)
        registers = ["bit bad;"]
        width += 1
        n += 1
        allow_zero = True
        note += " Additional clean witness qubit records any classical output mismatch."
    elif family == "LF-W":
        registers = ["bit parity;"]
        width += 1
        p = p + ["SET parity, 0;"] + [f"XOR c[{i}], parity;" for i in range(1,5)]
        p += [f"if (parity) {{ {gate('x',n)} }}"]
        n += 1
        targets = []
        for parity in (0,1):
            state = next(s for c,s in case["target"] if sum(c[1:])%2==parity)
            targets.append({index | (parity<<(n-1)): value for index,value in state.items()})
        note += " Witness qubit records the herald parity. Symbolic post enforces either exact parity/ray pair."
    elif family == "CTRL-READOUT":
        p = p + cond(0,[gate("x", n)])
        targets = [{0:1}, {1<<n:1}]
        n += 1
        note += " Witness retains the measured bit, whose two basis rays are allowed."
    if family != "CTRL-UNITARY":
        p = p + ["forget;"]
    c_width = width - sum(int(r.split("[",1)[1].split("]",1)[0]) if r.startswith("bit[") else 1
                          for r in registers)
    pre = pre_builder(n, width, initial)
    post = post_builder(n, targets, allow_zero)
    qasm = "\n".join(["OPENQASM 3;", 'include "stdgates.inc";', f"qubit[{n}] q;"]
                     + ([f"bit[{c_width}] c;"] if c_width else []) + registers + [""] + p) + "\n"
    return n, width, pre, qasm, post, note


def measure(case):
    n, width, pre, qasm, post, note = revised(case)
    directory = HERE / "runs" / case["family"] / case["variant"]
    directory.mkdir(parents=True, exist_ok=True)
    paths = [directory / name for name in ("pre.slsta", "program.qasm", "post.slsta")]
    for path, contents in zip(paths, (pre,qasm,post)):
        path.write_text(contents)
    start = time.perf_counter()
    try:
        result = subprocess.run([old.CLI,"ver","--slsta-sizes",*paths],capture_output=True,text=True,timeout=60)
        elapsed = time.perf_counter()-start
        raw = result.stderr + result.stdout
        code = result.returncode
        verdict = ("error" if code else "OK" if "verification process [OK]" in raw
                   else "failed" if "verification process [failed]" in raw else "unknown")
    except subprocess.TimeoutExpired as exc:
        elapsed = time.perf_counter()-start
        raw = (exc.stderr or b"").decode() + (exc.stdout or b"").decode()
        code, verdict = None, "timeout"
    (directory/"output.txt").write_text(raw)
    sizes = {phase:dict(states=int(s),transitions=int(t)) for phase,s,t in old.SIZE_LINE.findall(raw)}
    row = dict(family=case["family"],variant=case["variant"],qubits=n,classical_bits=width,
               verdict=verdict,expected=case["expected"],seconds=round(elapsed,4),exit_code=code,
               path=str(directory.relative_to(HERE)),note=note,sizes=sizes)
    ROWS.append(row)
    print(f"{row['family']:14} {row['variant']:25} {verdict:8} {elapsed:.4f}s",flush=True)
    if verdict != case["expected"]:
        print(raw[-2400:],flush=True)


def save():
    (HERE/"results.json").write_text(json.dumps(ROWS,indent=2)+"\n")
    fixed=("family","variant","qubits","classical_bits","verdict","expected","seconds","exit_code","path","note")
    with (HERE/"results.csv").open("w",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(fixed)+[f"{phase}_{kind}" for phase in PHASES for kind in DIMENSIONS])
        writer.writeheader()
        for row in ROWS:
            writer.writerow({**{key:row[key] for key in fixed},
                             **{f"{phase}_{kind}":value for phase,counts in row["sizes"].items() for kind,value in counts.items()}})


def main():
    cases=archived_cases()
    assert len(cases)==44
    for case in cases:
        measure(case)
    save()
    if any(row["verdict"]!=row["expected"] for row in ROWS):
        raise SystemExit(1)

if __name__=="__main__":
    main()
