import argparse
import csv
import ctypes
from functools import lru_cache
from importlib.util import spec_from_file_location, module_from_spec
from itertools import combinations
import json
import os
from pathlib import Path
import signal
import time

OUT = Path(__file__).resolve().parent
SMOKE = OUT.parent / "cq-lsta-smoke-20261217" / "run.py"
spec = spec_from_file_location("cq_smoke", SMOKE)
smoke = module_from_spec(spec)
spec.loader.exec_module(smoke)

TIME_LIMIT = 60.0
RSS_LIMIT = 10 * 1024**3
LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib")
LIBPROC.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                                ctypes.c_void_p, ctypes.c_int]
LIBPROC.proc_pidinfo.restype = ctypes.c_int


def resident_bytes(pid):
    # Darwin PROC_PIDTASKINFO starts with virtual_size and resident_size.
    data = (ctypes.c_uint64 * 12)()
    size = ctypes.sizeof(data)
    if LIBPROC.proc_pidinfo(pid, 4, 0, ctypes.byref(data), size) == size:
        return data[1]
    return None


def sparse_slsta_text(n, entries):
    nodes, lines, roots = {}, [], []

    @lru_cache(maxsize=None)
    def branch(depth, amplitudes):
        if depth == n:
            shape = (str(amplitudes[0][1] if amplitudes else 0),)
        else:
            left, right = [], []
            for index, value in amplitudes:
                (right if index & 1 else left).append((index >> 1, value))
            shape = (str(depth + 1), branch(depth + 1, tuple(left)),
                     branch(depth + 1, tuple(right)))
        if shape not in nodes:
            name = f"q{len(nodes)}"
            nodes[shape] = name
            children = f"({','.join(shape[1:])})" if len(shape) > 1 else ""
            lines.append(f"[{shape[0]},1]{children} -> {name}")
        return nodes[shape]

    stem = []
    seen = set()
    for store, state in entries:
        quantum = branch(0, tuple(sorted((index, value) for index, value in state.items() if value)))
        if (store, quantum) in seen:
            continue
        seen.add((store, quantum))
        j = len(roots)
        for i in reversed(range(len(store))):
            name = f"r{j}_{i}"
            stem.append(f"[{store[i]},1]({quantum}) -> {name}")
            quantum = name
        roots.append(quantum)
    return "\n".join(["Root States " + " ".join(roots), "Transitions", *stem, *lines]) + "\n"


def sparse_slsta(n, entries, path):
    path.write_text(sparse_slsta_text(n, entries))


def ghz(n):
    k = n // 2
    links = [smoke.gate("cx", j - 1, j) for j in range(2, n, 2)]
    start = [s for j in range(k) for s in smoke.bell(2*j, 2*j+1)] + links
    measurements = [s for j in range(1,k) for s in smoke.mreset(2*j,j-1)]
    corrections = [s for j in range(1,k) for i in range(j)
                   for s in smoke.cond(i,[smoke.gate("x",2*j+1)])]
    post = ((store, {0:1,(1<<n)-1:1}) for store in smoke.bits(k-1))
    return n,k-1,[((0,)*(k-1),{0:1})],start+measurements+corrections+links,post


def rep(n):
    t=(n-1)//2
    target={0:1,(1<<(n+1))-1:1}
    def initial():
        for weight in range(t+1):
            for error in combinations(range(n),weight):
                mask=sum(1<<q for q in error)
                yield (0,)*(n-1),{k^mask:v for k,v in target.items()}
    extraction = [s for j in range(n-1) for s in (smoke.gate("cx",j,n+1+j),smoke.gate("cx",j+1,n+1+j))]
    measurement = [s for j in range(n-1) for s in smoke.mreset(n+1+j,j)]
    def correction(history):
        prefix=[0]
        for bit in history:
            prefix.append(prefix[-1]^bit)
        complement=int(sum(prefix)>t)
        return [smoke.gate("x", i) for i,b in enumerate(prefix) if b^complement]
    program = extraction+measurement+smoke.decision(list(range(n-1)),correction)
    post = ((store,state) for store in smoke.bits(n-1) for state in (target,{}))
    return 2*n,n-1,initial(),program,post


def prepare(family, n, folder):
    if family=="LF-GHZ":
        qubits, width, pre, gates, post=ghz(n)
    else:
        qubits, width, pre, gates, post=rep(n)
    pre_path, qasm_path, post_path=[folder/name for name in ("pre.slsta","program.qasm","post.slsta")]
    sparse_slsta(qubits, pre, pre_path)
    sparse_slsta(qubits, post, post_path)
    qasm_path.write_text("\n".join(["OPENQASM 3;", 'include "stdgates.inc";',
                                   f"qubit[{qubits}] q;",f"bit[{width}] c;",*gates])+"\n")
    return (pre_path, qasm_path, post_path), qubits, width


def save(row):
    path=OUT/"results.json"
    records=json.loads(path.read_text()) if path.exists() else []
    records.append(row)
    path.write_text(json.dumps(records,indent=2)+"\n")
    fields=["family","n","qubits","classical_bits","attempt","verdict","seconds",
            "peak_rss_mib","generation_seconds","exit_code","stage","folder"]
    sizes=[f"{phase}_{kind}" for phase in ("pre_file","post_file","pre","post","before_inclusion")
           for kind in ("states","transitions")]
    with (OUT/"results.csv").open("w", newline="") as file:
        writer=csv.DictWriter(file,fieldnames=fields+sizes)
        writer.writeheader()
        for record in records:
            writer.writerow({**{name:record[name] for name in fields},
                             **{f"{phase}_{kind}":value for phase,count in record["sizes"].items()
                                for kind,value in count.items()}})


def run_with_limits(command, log):
    verdict=None
    with log.open("w") as file:
        start=time.monotonic()
        child=smoke.subprocess.Popen(command,stdout=file,stderr=smoke.subprocess.STDOUT)
        end=start+TIME_LIMIT

        def stop_child():
            try:
                os.kill(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            return os.wait4(child.pid, 0)

        try:
            while True:
                finished,status,usage=os.wait4(child.pid,os.WNOHANG)
                if finished:
                    break
                if time.monotonic()>=end:
                    verdict="timeout"
                else:
                    rss=resident_bytes(child.pid)
                    if rss is not None and rss>=RSS_LIMIT:
                        verdict="rss_limit"
                if verdict:
                    _,status,usage=stop_child()
                    break
                time.sleep(max(0,min(0.05,end-time.monotonic())))
        except BaseException:
            _,status,_=stop_child()
            child.returncode=os.waitstatus_to_exitcode(status)
            raise
        child.returncode=os.waitstatus_to_exitcode(status)
        elapsed=time.monotonic()-start
    return verdict, child.returncode, elapsed, usage.ru_maxrss/1024**2


def run(family,n):
    parent=OUT/"runs"/family/f"n{n}"
    parent.mkdir(parents=True,exist_ok=True)
    attempt=1
    while (parent/f"attempt-{attempt}").exists():
        attempt+=1
    folder=parent/f"attempt-{attempt}"
    folder.mkdir()
    gen_start=time.monotonic()
    inputs,qubits,width=prepare(family,n,folder)
    gen_sec=time.monotonic()-gen_start
    log=folder/"output.txt"
    print(f"Starting {family} n={n}, {qubits} qubits, attempt={attempt}; generated in {gen_sec:.3f}s",flush=True)
    verdict,code,elapsed,peak_rss_mib=run_with_limits(
        [str(smoke.CLI),"ver","--slsta-sizes",*(str(path) for path in inputs)],log)

    raw=log.read_text()
    sizes={phase:dict(states=int(states),transitions=int(transitions))
           for phase,states,transitions in smoke.SIZE_LINE.findall(raw)}
    if verdict is None:
        if code!=0:
            verdict="error"
        elif "verification process [OK]" in raw:
            verdict="OK"
        elif "verification process [failed]" in raw:
            verdict="failed"
        else:
            verdict="unknown"
    stage = ("inclusion reached" if "before_inclusion" in sizes else
             "execution reached" if "pre" in sizes and "post" in sizes else
             "files parsed" if "pre_file" in sizes else "no size snapshot")
    row=dict(family=family,n=n,qubits=qubits,classical_bits=width,attempt=attempt,verdict=verdict,
             seconds=round(elapsed,3),peak_rss_mib=round(peak_rss_mib,1),
             generation_seconds=round(gen_sec,3),exit_code=code,
             sizes=sizes,stage=stage,folder=str(folder.relative_to(OUT)))
    save(row)
    print(f"{family} n={n} {verdict} in {row['seconds']:.3f}s, peak RSS {row['peak_rss_mib']:.1f} MiB, {stage}",flush=True)
    return verdict


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("cases",nargs="+",help="Cases as GHZ:12 or REP:7, executed sequentially")
    parser.add_argument("--stop-on-limit",action="store_true",help="Stop this batch at the first incomplete case")
    options=parser.parse_args()
    if any((OUT/"runs").rglob("*.slsta.legacy")):
        parser.exit(1,"These historical inputs were reindexed. Use a separate run directory with the legacy verifier to reproduce the archived results.\n")
    for token in options.cases:
        family,n=token.split(":")
        n=int(n)
        if family not in ("GHZ","REP") or (family=="GHZ" and (n<4 or n%2)) or (family=="REP" and (n<3 or not n%2)):
            parser.error(f"Invalid case: {token}")
        verdict=run(f"LF-{family}",n)
        if options.stop_on_limit and verdict!="OK":
            break

if __name__=="__main__":
    main()
