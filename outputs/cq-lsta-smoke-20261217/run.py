from itertools import product, combinations
from fractions import Fraction
from pathlib import Path
import csv
import json
import re
import subprocess
import time
import sys
import os

HERE = Path(__file__).resolve().parent
CLI = Path(os.environ.get("AUTOQ", HERE.parent.parent / "build/cli/autoq")).resolve()
ROWS = []
SIZE_PHASES = ("pre", "post", "before_inclusion", "pre_file", "post_file")
SIZE_LINE = re.compile(r"^SLSTA_SIZE (\w+) states=(\d+) transitions=(\d+)$", re.MULTILINE)


def bits(width):
    return product((0, 1), repeat=width)


def slsta(n, entries):
    nodes, lines, roots, constants = {}, [], [], {}

    def branch(depth, vector):
        if depth == n:
            value = vector[0]
            label = str(value) if isinstance(value, int) else constants.setdefault(value, f"a{len(constants)}")
            shape = (label,)
        else:
            shape = (str(depth + 1), branch(depth + 1, vector[::2]), branch(depth + 1, vector[1::2]))
        if shape not in nodes:
            name = f"q{len(nodes)}"
            nodes[shape] = name
            children = f"({','.join(shape[1:])})" if len(shape) > 1 else ""
            lines.append(f"[{shape[0]},1]{children} -> {name}")
        return nodes[shape]

    seen = set()
    for store, state in entries:
        quantum = branch(0, tuple(state.get(k, 0) for k in range(1 << n)))
        if (store, quantum) in seen:
            continue
        seen.add((store, quantum))
        j = len(roots)
        for k in reversed(range(len(store))):
            name = f"r{j}_{k}"
            lines.append(f"[{store[k]},1]({quantum}) -> {name}")
            quantum = name
        roots.append(quantum)
    prefix = ["Constants", *(f"{name} := {value}" for value, name in constants.items())] if constants else []
    return "\n".join(prefix + ["Root States " + " ".join(roots), "Transitions"] + lines) + "\n"


def gate(name, *qubits):
    return f"{name} {', '.join(f'q[{q}]' for q in qubits)};"


def cond(i, yes, no=(), negative=False):
    result = [f"if ({'!' if negative else ''}c[{i}]) {{", *yes, "}"]
    return result + (["else {", *no, "}"] if no else [])


def decision(indices, fn, prefix=()):
    if not indices:
        return fn(prefix)
    i, *rest = indices
    return cond(i, decision(rest, fn, prefix + (1,)), decision(rest, fn, prefix + (0,)))


def mreset(q, i):
    return [f"c[{i}] = measure q[{q}];", *cond(i, [gate("x", q)])]


def bell(a, b):
    return [gate("h", a), gate("cx", a, b)]


def teleport(d, a, b, i):
    return [*bell(a, b), gate("cx", d, a), gate("h", d),
            *mreset(d, i), *mreset(a, i + 1), gate("swap", d, b)]


def run(family, variant, n, width, initial, program, target, expected, note, timeout=25):
    outdir = HERE / "runs" / family / variant
    outdir.mkdir(parents=True, exist_ok=True)
    pre, qasm, post = (outdir / name for name in ("pre.slsta", "program.qasm", "post.slsta"))
    pre.write_text(slsta(n, initial))
    qasm.write_text("\n".join(["OPENQASM 3;", 'include "stdgates.inc";', f"qubit[{n}] q;"]
                             + ([f"bit[{width}] c;"] if width else []) + program) + "\n")
    post.write_text(slsta(n, target))
    start = time.perf_counter()
    cmd = [str(CLI), "ver", "--slsta-sizes", str(pre), str(qasm), str(post)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        raw = proc.stdout + proc.stderr
        if proc.returncode != 0:
            verdict = "error"
        elif "verification process [OK]" in raw:
            verdict = "OK"
        elif "verification process [failed]" in raw:
            verdict = "failed"
        else:
            verdict = "unknown"
        code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        raw = (exc.stdout or b"").decode() + (exc.stderr or b"").decode()
        verdict, code = "timeout", None
    (outdir / "output.txt").write_text(raw)
    sizes = {phase: dict(states=int(states), transitions=int(transitions))
             for phase, states, transitions in SIZE_LINE.findall(raw)}
    row = dict(id=family, variant=variant, qubits=n, classical_bits=width, expected=expected,
               verdict=verdict, exit_code=code, seconds=round(time.perf_counter()-start, 4),
               note=note, files=str(outdir.relative_to(HERE)), sizes=sizes)
    ROWS.append(row)
    print(f"{family:15} {variant:22} {verdict:9} ({row['seconds']:.3f}s)", flush=True)
    if verdict != expected:
        print(raw[-1600:], flush=True)


def all_posts(width, state, zero=False):
    return [(store, target) for store in bits(width) for target in ([state, {}] if zero else [state])]


def ghz():
    for n in (4, 6, 8):
        k = n//2
        links = [gate("cx", j-1, j) for j in range(2, n, 2)]
        measurements = [s for j in range(1, k) for s in mreset(2*j, j-1)]
        start = [s for j in range(k) for s in bell(2*j, 2*j+1)] + links + measurements
        corrections = [cond(i, [gate("x", 2*j+1)]) for j in range(1,k) for i in range(j)]
        for mutant in (False, True):
            program = start + [s for block in corrections[:len(corrections)-int(mutant)] for s in block] + links
            run("LF-GHZ", f"n{n}-{'omit-X' if mutant else 'good'}", n, k-1, [((0,)*(k-1), {0:1})],
                program, all_posts(k-1, {0:1, (1<<n)-1:1}), "failed" if mutant else "OK",
                "Prefix XOR lowered to conditional X gates.")


def rep():
    for n in (3,5):
        t = (n-1)//2
        target = {0:1,(1<<(n+1))-1:1}
        initial = []
        for w in range(t+1):
            for e in combinations(range(n), w):
                mask = sum(1<<q for q in e)
                initial.append(((0,)*(n-1), {k^mask:v for k,v in target.items()}))
        extraction = [s for j in range(n-1) for s in (gate("cx",j,n+1+j),gate("cx",j+1,n+1+j))]
        measurement = [s for j in range(n-1) for s in mreset(n+1+j,j)]
        for mutant in (False, True):
            def correction(history):
                p=[0]
                for bit in history:
                    p.append(p[-1]^bit)
                flip=int(sum(p)>t+mutant)
                return [gate("x",i) for i,b in enumerate(p) if b^flip]
            program = extraction + measurement + decision(list(range(n-1)),correction)
            run("LF-REP",f"n{n}-{'threshold-plus-one' if mutant else 'good'}",2*n,n-1,initial,program,
                all_posts(n-1,target,zero=True),"failed" if mutant else "OK",
                f"All {len(initial)} light errors; host-generated threshold decision tree; null projections explicitly allowed.")


def lrcx():
    pre = {0:1,3:1,12:1,15:1}
    target = {k^((1<<3) if k&(1<<1) else 0):v for k,v in pre.items()}
    start = bell(4,5) + bell(6,7) + [gate("cx",5,6),gate("h",5)] + mreset(5,0) + mreset(6,1)
    start += [gate("cx",1,4)] + mreset(4,2) + [gate("cx",7,3),gate("h",7)] + mreset(7,3)
    for mutant in (False, True):
        p = start + cond(1,[gate("x",3)]) + cond(2,[gate("x",3)]) + cond(3,[gate("z",1)])
        if not mutant:
            p += cond(0,[gate("z",1)])
        run("LF-LRCX","omit-phase-parity" if mutant else "good",8,4,[((0,)*4,pre)],p,all_posts(4,target),
            "failed" if mutant else "OK","Two Bell links, one swap, remote CNOT Choi target.")


def mbqc():
    pre = {0:1,3:1}
    target = {0:"1+eipi(1/4)", 3:"1+eipi(1/4)", 1:"1-eipi(1/4)", 2:"1-eipi(1/4)"}
    entangle = [gate("h",2),gate("cz",1,2)]
    end = lambda i:[gate("h",1), *mreset(1,i),gate("swap",1,2)]
    for mutant in (False, True):
        phase = [gate("t",1)] if mutant else cond(0,[gate("tdg",1)],[gate("t",1)])
        program = entangle + end(0) + entangle + phase + end(1) + cond(1,[gate("x",1)]) + cond(0,[gate("z",1)])
        run("LF-MBQC","constant-angle-sign" if mutant else "good",3,2,[((0,0),pre)],program,all_posts(2,target),
            "failed" if mutant else "OK","J(0) then J(pi/4), deferred Pauli frame, Choi target HTH.")


def boolean():
    for k in (1,2):
        result = 2*k
        start = [gate("h",i) for i in range(2*k)] + [gate("ccx",i,k+i,result) for i in range(k)]
        start += [s for i in range(2*k) for s in mreset(i,i)]
        for mutant in (False, True):
            p = start + [s for i in range(k-mutant) for s in cond(i,cond(k+i,[gate("x",result)]))]
            run("LF-BOOL",f"k{k}-{'omit-term' if mutant else 'good'}",2*k+1,2*k,[((0,)*(2*k),{0:1})],p,
                all_posts(2*k,{0:1}),"failed" if mutant else "OK","CCX oracle independent of nested-guard correction.")


def inject():
    start = [gate("h",2),gate("t",2),gate("cx",1,2)] + mreset(2,0)
    for mutant in (False,True):
        p = start + ([] if mutant else cond(0,[gate("s",1)]))
        run("LF-INJECT","omit-S" if mutant else "good",3,1,[((0,),{0:1,3:1})],p,
            all_posts(1,{0:1,3:"eipi(1/4)"}),"failed" if mutant else "OK","Single T injection on half of a Bell pair.")


def swap():
    start = teleport(1,2,3,0) + teleport(1,2,3,2)
    for mutant in (False,True):
        fixes = cond(2,[gate("z",1)]) + cond(3,[gate("x",1)]) + cond(0,[gate("z",1)])
        if not mutant:
            fixes += cond(1,[gate("x",1)])
        run("LF-SWAP","forget-first-X-byproduct" if mutant else "good",4,4,[((0,)*4,{0:1,3:1})],start+fixes,
            all_posts(4,{0:1,3:1}),"failed" if mutant else "OK","Two fixed teleportation hops, frame corrections at exit.")


def qft():
    pre = {0:1,1:-1,2:"eipi(1/2)",3:"-eipi(1/2)"}
    for mutant in (False,True):
        p = [gate("h",0)] + mreset(0,0) + ([] if mutant else cond(0,[gate("sdg",1)]))
        p += [gate("h",1)] + mreset(1,1)
        post = [((1,0),{0:1})] + [(c,{}) for c in bits(2)]
        run("LF-QFT","n2-omit-feedback" if mutant else "n2-support",2,2,[((0,0),pre)],p,post,
            "failed" if mutant else "OK","One exact eigenphase, joint output support only; no distribution claim.")

    phase = 3
    pre3 = {k: (1 if k == 0 else f"eipi({2*phase*k}/8)") for k in range(8)}
    for mutant in (False,True):
        p = [gate("h",2)] + mreset(2,0) + cond(0,[gate("sdg",1)]) + [gate("h",1)] + mreset(1,1)
        p += ([] if mutant else cond(0,[gate("tdg",0)])) + cond(1,[gate("sdg",0)]) + [gate("h",0)] + mreset(0,2)
        post = [((1,1,0),{0:1})] + [(c,{}) for c in bits(3)]
        run("LF-QFT","n3-omit-Tdg-feedback" if mutant else "n3-support",3,3,[((0,0,0),pre3)],p,post,
            "failed" if mutant else "OK","One exact eigenphase with Sdg and Tdg feedback, joint support only.")


def flag():
    stabilizers = ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ")
    # Fig. 2(d), a two-qubit Pauli fault just after data coupling b or c.
    faults = {1: {"I":"IIZXI","X":"IXZXI","Y":"IYZXI","Z":"IZZXI"},
              2: {"I":"IIIXI","X":"IIXXI","Y":"IIYXI","Z":"IIZXI"}}

    def syndrome(operator):
        return tuple(sum(p != q and p != "I" and q != "I" for p, q in zip(s, operator))%2
                     for s in stabilizers)

    decoder = {syndrome(hook): [gate(p.lower(),q) for q,p in enumerate(hook) if p!="I"]
               for after in faults.values() for hook in after.values()}
    assert len(decoder) == 7 and (0,)*4 not in decoder

    def pauli(state, operator):
        for i, p in enumerate(operator):
            if p == "X":
                state = {key ^ (1 << i): value for key, value in state.items()}
            if p == "Z":
                state = {key: -value if key & (1 << i) else value for key, value in state.items()}
        return state

    logical_zero = {0: 1}
    for stabilizer in stabilizers:
        projected = pauli(logical_zero, stabilizer)
        logical_zero = {key: logical_zero.get(key, 0) + projected.get(key, 0)
                        for key in logical_zero.keys() | projected.keys()}
    target = {**logical_zero, **{key ^ 63: value for key, value in logical_zero.items()}}

    def coupling(q, p):
        if p == "X":
            return [gate("h",q),gate("cx",q,6),gate("h",q)]
        return [gate("cx",q,6)] if p == "Z" else []

    recovery = []
    for j, stabilizer in enumerate(stabilizers):
        recovery += [s for q, p in enumerate(stabilizer) for s in coupling(q,p)] + mreset(6,j+2)
    correction = decision(list(range(2,6)),lambda s:decoder.get(tuple(s),[]))
    cases = [(None,"I",False)] + [(loc,p,False) for loc in faults for p in faults[loc]] + [(1,"I",True)]
    for loc, fault, mutant in cases:
        def inject_fault(q):
            return ([gate(fault.lower(),q)] if fault!="I" else []) + [gate("z",6)] if loc==q else []
        extract = [gate("h",7)] + coupling(0,"X") + [gate("cx",7,6)] + coupling(1,"Z") + inject_fault(1)
        extract += coupling(2,"Z") + inject_fault(2) + [gate("cx",7,6)] + coupling(3,"X")
        extract += mreset(6,0) + [gate("h",7)] + mreset(7,1)
        p = extract + cond(1,recovery + ([] if mutant else correction))
        observed = (0,1,*syndrome(faults[loc][fault])) if loc is not None else (0,)*6
        post = [(observed,target)] + [(c,{}) for c in bits(6)]
        label = f"after-{'b' if loc==1 else 'c'}-{fault}Z" if loc is not None else "no-fault"
        run("LF-FLAG","omit-hook-recovery" if mutant else label,
            8,6,[((0,)*6,target)],p,post,"failed" if mutant else "OK",
            "First XZZXI flagged extraction, Fig. 2(d) selected hook fault, ideal subsequent syndrome extraction, encoded Choi target. Restricted fault schedule.")


def w_state():
    n = 4
    p = Fraction(1,10)
    # At delta=0.4, the exact product seed is (3|0>+|1>)^4 up to scale.
    seeded = {k<<4:3**(n-bin(k).count("1")) for k in range(1<<n)}
    weight_one = {k:v for k,v in seeded.items() if bin(k).count("1")==1}
    start = bell(0,1) + bell(2,3) + [gate("cx",1,2)] + mreset(2,0) + cond(0,[gate("x",3)]) + [gate("cx",1,2)]
    couple = [gate("cz",q,n+q) for q in range(n)]
    read = [gate("h",q) for q in range(n)] + [s for q in range(n) for s in mreset(q,q+1)]
    odd_probability = sum(p**w*(1-p)**(n-w) for w in (1,3) for _ in combinations(range(n),w))
    fidelity = n*p*(1-p)**(n-1)/odd_probability
    for variant in ("seeded-parity","omit-CZ","replace-odd-state-with-W"):
        program = start + (couple[:-1] if variant=="omit-CZ" else couple) + read
        post=[]
        for store in bits(1+n):
            parity=sum(store[1:])%2
            state={k:v for k,v in seeded.items() if bin(k).count("1")%2==parity}
            if variant=="replace-odd-state-with-W" and parity:
                state=weight_one
            post.append((store,state))
        run("LF-W",variant,2*n,1+n,[((0,)*(1+n),seeded)],program,post,
            "OK" if variant=="seeded-parity" else "failed",
            f"Seed supplied in precondition; no optional flag checks; ideal odd parity P={odd_probability}, W fidelity={fidelity} by closed form.")
    native = start + [gate("ry(0.6435011087932844)",n+q) for q in range(n)] + couple + read
    run("LF-W","native-rotation-probe",2*n,1+n,[((0,)*(1+n),{0:1})],native,post,"error",
        "Native Ry for delta=0.4 is outside the branch gate subset; post is unused by the rejected program.")


def controls():
    for mutant in (False,True):
        p = [gate("h",0)] + [gate("cx",0,k) for k in range(1,4)]
        p += [gate("z",0)] if mutant else []
        run("CTRL-UNITARY","relative-Z" if mutant else "good",4,0,[((),{0:1})],p,[((),{0:1,15:1})],
            "failed" if mutant else "OK","Unitary GHZ; zero-length stem.")
    for flip in (False, True):
        p = ([gate("x",0)] if flip else []) + mreset(0,0)
        run("CTRL-READOUT","flip-before-readout" if flip else "original",1,1,[((0,),{0:1,1:2})],p,
            all_posts(1,{0:1}),"OK",f"Same input and CQ support; Born P(1)={1 if flip else 4}/5.")


def main():
    if any((HERE/"runs").rglob("*.slsta.legacy")):
        sys.exit("These historical inputs were reindexed. Use a separate run directory with the legacy verifier to reproduce the archived results.")
    for fn in (ghz,rep,lrcx,mbqc,boolean,inject,swap,flag,qft,w_state,controls):
        fn()
    (HERE/"results.json").write_text(json.dumps(ROWS,indent=2)+"\n")
    dimensions = ("states", "transitions")
    columns = ["id", "variant", "qubits", "classical_bits", "verdict"]
    size_columns = [f"{phase}_{dimension}" for phase in SIZE_PHASES for dimension in dimensions]
    with (HERE/"automata-sizes.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns + size_columns)
        writer.writeheader()
        for row in ROWS:
            writer.writerow({**{column: row[column] for column in columns},
                             **{f"{phase}_{dimension}": row["sizes"].get(phase, {}).get(dimension)
                                for phase in SIZE_PHASES for dimension in dimensions}})
    if any(row["expected"]!=row["verdict"] for row in ROWS) or any(
            set(row["sizes"]) != (set(SIZE_PHASES) if row["verdict"] in ("OK","failed")
                                  else set(SIZE_PHASES) - {"before_inclusion"}) for row in ROWS):
        sys.exit(1)


if __name__ == "__main__":
    main()
