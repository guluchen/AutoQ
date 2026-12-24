"""Prepare the repository's own CQ obligations for the two external engines."""
import argparse
import json
from pathlib import Path
import re
from fractions import Fraction as F
from functools import lru_cache
from types import SimpleNamespace

from generate import ROOT
from generate import prepare, inverse
from compare import hqbricks_input
from channel import phase

CQ = ROOT.parent


def parse_program(text):
    width = int(re.search(r"qubit\[(\d+)\]", text)[1])
    registers = {}
    for count, name in re.findall(r"^bit(?:\[(\d+)\])? (\w+);", text, re.M):
        for i in range(int(count or "1")):
            registers[f"{name}[{i}]" if count else name] = len(registers)
    tokens = iter(re.findall(r"if\s*\([^)]*\)|else\b|[{}]|[^{};]+;", re.sub(r"//.*", "", text)))
    words = [word.strip() for word in tokens if word.strip()]
    cursor = 0
    def read():
        nonlocal cursor
        word = words[cursor]
        cursor += 1
        return word
    def bit(name):
        return ("bit", registers[name])
    def block():
        ops = []
        while cursor < len(words):
            word = read()
            if word == "}":
                break
            if word.startswith(("OPENQASM","include","qubit","bit","forget")):
                continue
            if word.startswith("if"):
                guard = word[2:].strip()[1:-1]
                expr = ("not", bit(guard[1:])) if guard.startswith("!") else bit(guard)
                assert read() == "{"
                yes = block()
                no = []
                if cursor < len(words) and words[cursor] == "else":
                    read()
                    assert read() == "{"
                    no = block()
                ops.append(("if",expr,yes,no))
                continue
            if "measure" in word:
                dest, q = re.fullmatch(r"(\S+)\s*=\s*measure q\[(\d+)\];",word).groups()
                ops.append(("measure",int(q),registers[dest]))
                continue
            gate, args = word[:-1].split(maxsplit=1)
            args = [arg.strip() for arg in args.split(",")]
            if gate == "SET":
                ops.append(("set",registers[args[0]],args[1]=="1"))
            elif gate in ("AND","OR","XOR","COPY","NOT"):
                dest = registers[args[-1]]
                expr = bit(args[0])
                if gate == "NOT":
                    expr = ("not", expr)
                elif gate != "COPY":
                    sources = args[1:-1] if gate == "XOR" and len(args) > 2 else args[1:]
                    for name in sources:
                        expr = (gate.lower(),expr,bit(name))
                ops.append(("if",expr,[("set",dest,True)],[("set",dest,False)]))
            else:
                q = [int(re.fullmatch(r"q\[(\d+)\]",a)[1]) for a in args]
                if gate in ("t","tdg","s","sdg"):
                    ops.append(("p",q[0],dict(t=F(1,8),tdg=F(7,8),s=F(1,4),sdg=F(3,4))[gate]))
                elif gate == "y":
                    ops.extend([("p",q[0],F(3,4)),("x",q[0]),("p",q[0],F(1,4))])
                elif gate in ("h","x","z","cx","cz","ccx","swap"):
                    ops.append((gate,*q))
                else:
                    raise ValueError(f"Unsupported exact gate {gate}")
        return ops
    return width,len(registers),block()


def read_ket(path):
    text = path.read_text()
    root = re.search(r"Root States (\S+)",text)[1]
    constants = dict(re.findall(r"^(\w+) := (.*)$",text,re.M))
    rules = {}
    for label, color, children, name in re.findall(r"^\[([^,]+),(\d+)\](?:\(([^)]*)\))? -> (\w+)",text,re.M):
        if name in rules:
            raise ValueError("Several input colors require a dedicated preparation")
        rules[name] = (label,children.split(",") if children else [])
    @lru_cache(None)
    def visit(node):
        label, children = rules[node]
        if len(children)==1:
            return visit(children[0])
        if children:
            return {str(i)+basis:amplitude for i,child in enumerate(children)
                    for basis,amplitude in visit(child).items()}
        if label=="0":
            return {}
        expression = constants.get(label,label).replace("(-1)*a","-1").replace("*a","")
        if expression=="a":
            expression="1"
        if expression in ("1","-1"):
            return {"":0 if expression=="1" else 4}
        match = re.fullmatch(r"(-?)eipi\((.+)\)",expression)
        if not match:
            raise ValueError(f"Non-phase input amplitude {expression}")
        return {"":int(4*F(match[2])+4*bool(match[1]))%8}
    return visit(root)


def prepare_affine(ket):
    """Synthesize uniform affine states with linear phases and pairwise signs."""
    base = next(iter(ket))
    width = len(base)
    active = [i for i in range(width) if len({k[i] for k in ket}) > 1]
    pivots = []
    for i in active:
        if len({tuple(k[j] for j in pivots+[i]) for k in ket})==2**(len(pivots)+1):
            pivots.append(i)
    if len(ket)!=2**len(pivots):
        raise ValueError("Non-affine support")
    indexed = {tuple(int(k[i]) for i in pivots):k for k in ket}
    zero = (0,)*len(pivots)
    origin = indexed[zero]
    units = [tuple(int(i==j) for i in range(len(pivots))) for j in range(len(pivots))]
    linear = [(ket[indexed[unit]]-ket[origin])%8 for unit in units]
    ops = [("h",q) for q in pivots]
    for j,coef in enumerate(linear):
        if coef:
            ops.append(("p",pivots[j],F(coef,8)))
    for j in range(len(pivots)):
        for k in range(j+1,len(pivots)):
            index = tuple(int(i in (j,k)) for i in range(len(pivots)))
            extra = (ket[indexed[index]]-ket[origin]-linear[j]-linear[k])%8
            if extra==4:
                ops.append(("cz",pivots[j],pivots[k]))
            elif extra:
                raise ValueError("Non-Clifford quadratic phase")
    for i in range(width):
        if i in pivots:
            continue
        if origin[i]=="1":
            ops.append(("x",i))
        for j,unit in enumerate(units):
            if indexed[unit][i]!=origin[i]:
                ops.append(("cx",pivots[j],i))
    expected = {basis:phase((v-ket[origin])*4) for basis,v in ket.items()}
    generated = prepare(ops,width)
    scale = next(iter(generated.values()))
    from channel import multiply
    if generated != {b:multiply(scale,v) for b,v in expected.items()}:
        raise ValueError("Preparation does not match the source sLSTA")
    return ops


def rep(n, bits, decoder):
    """Generate every weight <= floor((n-1)/2) via majority complementation."""
    target = [("h",n)] + [("cx",n,i) for i in range(n)]
    ops = list(target)
    for i in range(n):
        ops += [("h",2*n+i),("measure",2*n+i,bits+i)]
    threshold = n//2+1
    counter = bits+n
    for i in range(n):
        flag = ("bit",bits+i)
        for j in reversed(range(1,min(i+1,threshold)+1)):
            dest = counter+j-1
            condition = flag if j==1 else ("and",flag,("bit",dest-1))
            ops.append(("if",condition,[("set",dest,True)],[]))
    for i in range(n):
        error = ("xor",("bit",bits+i),("bit",counter+threshold-1))
        ops.append(("if",error,[("x",i)],[]))
    if decoder:
        for i in range(n-1):
            syndrome = ("xor",("bit",bits+i),("bit",bits+i+1))
            ops.append(("if",syndrome,[("set",i,True)],[]))
        for i in range(2,bits):
            ops.append(("set",i,True))
    return ops,target,3*n,counter+threshold


def render(nq,nb,ops):
    def expr(condition):
        op,*args = condition
        if op=="bit":
            return f"c[{args[0]}]"
        if op=="not":
            return "!("+expr(args[0])+")"
        symbol = {"xor":"^","or":"|","and":"&"}[op]
        return f"({expr(args[0])} {symbol} {expr(args[1])})"
    def emit(ops):
        lines = []
        for op,*args in ops:
            if op=="if":
                lines += ["if ("+expr(args[0])+") {",*emit(args[1]),"}"]
                if args[2]:
                    lines += ["else {",*emit(args[2]),"}"]
            elif op=="set":
                lines.append(f"c[{args[0]}] = {str(args[1]).lower()};")
            elif op=="measure":
                lines.append(f"c[{args[1]}] = measure q[{args[0]}];")
            elif op=="p":
                angle = 2*args[1]
                lines.append(f"p(pi * {angle.numerator} / {angle.denominator}) q[{args[0]}];")
            else:
                lines.append(op+" "+", ".join(f"q[{i}]" for i in args)+";")
        return lines
    return "\n".join(["OPENQASM 3.0;",'include "stdgates.inc";',f"qubit[{nq}] q;",
                      *([f"bit[{nb}] c;"] if nb else []),*emit(ops)])+"\n"


def input_cases(path):
    text = path.read_text()
    root = re.search(r"Root States (\S+)",text)[1]
    rules = {}
    for label, color, children, name in re.findall(r"^\[([^,]+),(\d+)\](?:\(([^)]*)\))? -> (\w+)",text,re.M):
        rules.setdefault(name, []).append((label,int(color),children.split(",") if children else []))
    result = {}
    def visit(current, store):
        if len(rules[current][0][2])==1:
            for label, _, children in rules[current]:
                visit(children[0],store+(int(label),))
            return
        children = rules[current][0][2]
        amplitudes = [int(rules[node][0][0]) for node in children]
        prep = [("h",0)] if amplitudes==[1,1] else [("x",0)] if amplitudes==[0,1] else []
        result[store] = prep
    visit(root,())
    return result


def multi_input(name, folder, program, bits):
    base = CQ/name
    original = input_cases(base/"pre.slsta")
    expected = input_cases(base/"post.slsta")
    if name.endswith("/forget"):
        expected = {k:expected[()] for k in original}
    conditions = []
    for index,(store,prep) in enumerate(original.items()):
        if name.endswith("/classical-instructions"):
            out = next(s for s in expected if s[:2]==store[:2])
        elif name.endswith("/xor"):
            out = store[:2]+(store[0]^store[1]^store[2],)
        else:
            out = store
        post = expected[out]
        check = []
        if not name.endswith("/forget"):
            for i,v in enumerate(out):
                cond = ("not",("bit",i)) if v else ("bit",i)
                check.append(("if",cond,[("set",bits,True)],[]))
            check.append(("if",("bit",bits),[("x",1)],[]))
        init = [("set",i,bool(v)) for i,v in enumerate(store)] + [("set",bits,False)]
        program_at_input = init+prep+program+check
        conditions.append((program_at_input,post))
    multi_jobs(name, folder, 2, bits+1, conditions)


def multi_jobs(name,folder,width,bits,conditions):
    for index,(candidate,post) in enumerate(conditions):
        case = folder / str(index)
        case.mkdir(exist_ok=True)
        spec = SimpleNamespace(qubit_count=width,bit_count=bits,operations=candidate)
        request = json.loads(hqbricks_input(spec))
        request.update(qout=list(range(width)),cout=[],probes=[dict(name=str(index),prep=[],undo=inverse(post),allowed=[""])])
        (case/"hq.json").write_text(json.dumps(request,default=str)+"\n")
        left = case/"reference.qasm"
        right = case/"candidate.qasm"
        left.write_text(render(width,0,post))
        right.write_text(render(width,bits,candidate))
        job = dict(id=name,left_abs=str(left.resolve()),right_abs=str(right.resolve()),
                   input_pairs=[],output_pairs=[f"quantum:q[{i}]=quantum:q[{i}]" for i in range(width)])
        (case/"irene.json").write_text(json.dumps(job))


def weighted_seed(name, folder, program, bits):
    # A successful projection of two Hadamard ancillas prepares (3|0>+|1>)/4.
    # The test reports a failure only if this preparation succeeded.
    nq = 9
    def new_q():
        nonlocal nq
        nq += 1
        return nq-1
    def measure(q):
        nonlocal bits
        bit = bits
        bits += 1
        return ("measure",q,bit), ("bit",bit)
    def seed(q, a, b):
        return [("h",a),("h",b),("ccx",a,b,q),("h",a),("h",b)]
    def combine(op, exprs):
        result = exprs[0]
        for expr in exprs[1:]:
            result = (op,result,expr)
        return result
    prep, success = [], []
    for q in range(4,8):
        a,b = new_q(),new_q()
        prep += seed(q,a,b)
        for wire in (a,b):
            operation, bit = measure(wire)
            prep.append(operation)
            success.append(("not",bit))
    ops = prep+program
    bad = []
    for q in range(4):
        operation, bit = measure(q)
        ops.append(operation)
        bad.append(bit)
    operation, parity = measure(8)
    ops.append(operation)
    alternate = "replace-odd" in name
    if not alternate:
        ops += [("if",parity,[("z",q)],[]) for q in range(4,8)]
    # A projection onto (-|0>+3|1>) detects any departure from the expected
    # product state. All four tests have zero probability on the target.
    for q in range(4,8):
        a,b = new_q(),new_q()
        ops += [("z",q),("x",q)] + seed(q,a,b)
        terms = []
        for wire in (q,a,b):
            operation, bit = measure(wire)
            ops.append(operation)
            terms.append(("not",bit))
        violation = combine("and",terms)
        bad.append(("and",("not",parity),violation) if alternate else violation)
    if alternate:
        # Test the odd sector independently on another copy of the specified
        # precondition. Adjacent SWAP tests and Hamming weight one characterize W.
        odd = prep+program
        for q in range(4):
            operation, bit = measure(q)
            odd.append(operation)
        operation, sector = measure(8)
        odd.append(operation)
        violations = []
        for q in range(4,7):
            ancilla = new_q()
            odd += [("h",ancilla),("cx",q,q+1),("ccx",ancilla,q+1,q),("cx",q,q+1),("h",ancilla)]
            operation,bit = measure(ancilla)
            odd.append(operation)
            violations.append(bit)
        observed = []
        for q in range(4,8):
            operation,bit = measure(q)
            odd.append(operation)
            observed.append(bit)
        violations.append(combine("and",[("not",b) for b in observed]))
        violations.extend(("and",observed[i],observed[j]) for i in range(4) for j in range(i+1,4))
        # The two checks run sequentially on independent register copies.
        from generate import shift_bits
        def shift_wires(ops, offset):
            result = []
            for op,*args in ops:
                if op=="if":
                    result.append((op,args[0],shift_wires(args[1],offset),shift_wires(args[2],offset)))
                elif op=="set":
                    result.append((op,*args))
                elif op in ("p","measure"):
                    result.append((op,args[0]+offset,args[1]))
                else:
                    result.append((op,*(q+offset for q in args)))
            return result
        offset = bits
        odd_condition = ("and",sector,combine("or",violations))
        odd_check = ("and",combine("and",success),odd_condition)
        odd_ops = shift_wires(shift_bits(odd+[("if",odd_check,[("set",bits,True)],[])],offset),nq)
        nq *= 2
        bits = 2*bits+1
        ops += [("set",2*offset,False)]+odd_ops
        bad.append(("bit",2*offset))
    failure = bits
    reject = ("and",combine("and",success),combine("or",bad[:-1] if alternate else bad))
    if alternate:
        reject = ("or",reject,bad[-1])
    ops += [("if",reject,
             [("set",failure,True)],[("set",failure,False)])]
    bits += 1
    request = dict(qubits=nq,bits=bits,operations=ops,qout=[],cout=[failure],
                   probes=[dict(name="weighted",prep=[],undo=[],allowed=["0"])])
    (folder/"hq.json").write_text(json.dumps(request,default=str)+"\n")
    left = folder/"reference.qasm"
    right = folder/"candidate.qasm"
    left.write_text(render(1,1,[("set",0,False)]))
    right.write_text(render(nq,bits,ops))
    job = dict(id=name,left_abs=str(left.resolve()),right_abs=str(right.resolve()),
               input_pairs=[],output_pairs=[f"classical:c[0]=classical:c[{failure}]"])
    (folder/"irene.json").write_text(json.dumps(job))


def make(name, folder):
    base = CQ/name
    family = name.split("/")[0]
    folder.mkdir(parents=True,exist_ok=True)
    try:
        width,bits,program = parse_program((base/"program.qasm").read_text())
        nq, nb = width,bits
        if family=="LF-REP":
            pre,post,nq,nb = rep(width//2,bits,"classical-decoder" in name)
        elif family=="CTRL-READOUT":
            # The first measurement separates the two input basis components.
            # The branch-universal obligation is independent of their weights.
            conditions = []
            for v in (0,1):
                prep = [("x",0)] if v else []
                outcome = v ^ ("flip-before" in name)
                conditions.append((prep+program, [("x",1)] if outcome else []))
            multi_jobs(name,folder,width,bits,conditions)
            return
        elif family=="LF-W":
            weighted_seed(name,folder,program,bits)
            return
        elif family=="Examples":
            if "read-after-forget" in name or "wrong-color" in name:
                raise ValueError("AutoQ-only invalid operation or color assertion")
            if "feedback-missing-outcome" in name:
                pre,post = [],[("h",0)]
            else:
                multi_input(name,folder,program,bits)
                return
        else:
            pre = prepare_affine(read_ket(base/"pre.slsta"))
            post = prepare_affine(read_ket(base/"post.slsta")) if family!="LF-MBQC" else pre+[("h",1),("p",1,F(1,8)),("h",1)]
        # The tested side must reproduce the target ray on all original qubits.
        # The extra error-sampling wires are hidden on both sides.
        candidate = [("set",i,False) for i in range(nb)]+pre+program
        spec = SimpleNamespace(qubit_count=nq,bit_count=nb,operations=candidate)
        request = json.loads(hqbricks_input(spec))
        request.update(qout=list(range(width)),cout=[],probes=[dict(name="all",prep=[],undo=inverse(post),allowed=[""])])
        (folder/"hq.json").write_text(json.dumps(request,default=str)+"\n")
        left = folder/"reference.qasm"
        right = folder/"candidate.qasm"
        left.write_text(render(width,0,post))
        right.write_text(render(nq,nb,candidate))
        job = dict(id=name,left_abs=str(left.resolve()),right_abs=str(right.resolve()),
                   input_pairs=[],output_pairs=[f"quantum:q[{i}]=quantum:q[{i}]" for i in range(width)])
        (folder/"irene.json").write_text(json.dumps(job))
    except ValueError as exc:
        (folder/"reason.txt").write_text(str(exc))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    for name in json.loads((CQ/"cases.json").read_text()):
        make(name,args.output/name)
