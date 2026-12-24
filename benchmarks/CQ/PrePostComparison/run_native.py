"""Run the native ver and HQbricks assertion paths. Python only measures and reports."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
from statistics import median
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
CQ = ROOT.parent
sys.path.insert(0, str(ROOT.parents[2] / "outputs/irene-hqbricks-cq"))
from irene_run import run_process

def run(command, timeout, reps, parse):
    samples = []
    with tempfile.TemporaryDirectory() as temp:
        log = Path(temp) / "run.log"
        for repetition in range(reps):
            limit, code, elapsed, memory = run_process(command, timeout, log, os.environ.copy())
            text = log.read_text()
            data = {"wall_ms": elapsed*1000, "rss_mib": memory}
            if limit or code:
                data.update(status=limit or "error", detail=text[-240:].strip())
            else:
                data.update(parse(text))
            samples.append(data)
            if limit or code or elapsed > 2:
                break
    result = samples[-1].copy()
    if any(t["status"] != result["status"] for t in samples):
        raise ValueError(f"Unstable verdict: {command}")
    for key, value in result.items():
        if isinstance(value, (int,float)):
            result[key] = round(median(t[key] for t in samples), 6)
    result["runs"] = len(samples)
    return result

def autoq_output(log):
    match = re.search(r"verification process \[(OK|failed)\]", log)
    if not match:
        raise ValueError(log[:200])
    times = {k: int(v)/1e6 for k,v in re.findall(r"(\w+)_ns=(\d+)", log)}
    sizes = {key + "_" + label: int(v) for key, s, t in
             re.findall(r"SLSTA_SIZE (\w+) states=(\d+) transitions=(\d+)", log)
             for label,v in (("states",s),("transitions",t))}
    total = sum(times[key] for key in ("execution","preparation","inclusion"))
    return {"status":match[1], "ms":total, **{key+"_ms": v for key,v in times.items()},
            "gates_pct":times["gates"]/total*100, "measurement_pct":times["measurement"]/total*100,
            "execution_pct":times["execution"]/total*100, "inclusion_pct":times["inclusion"]/total*100,
            **sizes}

def hq_output(log):
    time = float(re.search(r"HQ_TIME (\S+)",log)[1])
    result = re.search(r"HQ_RESULT (\S+)",log)[1]
    return {"status":result, "ms":time*1000,
            "detail":" | ".join(line[6:][:96] for line in log.splitlines() if line.startswith("PROBE ") and not line.endswith(" proved"))}

def irene_output(log):
    payload = json.loads(next(line[12:] for line in log.splitlines() if line.startswith("RESULT_JSON=")))["results"][0]
    return {"status":payload.get("verdict") or payload["status"], "ms":payload["tool_time_sec"]*1000,
            "detail":payload.get("message") or payload.get("native_result") or payload.get("evidence") or ""}

def multi_run(binary, job, tool, args, parse):
    files = sorted(job.glob("*/"+tool+".json"))
    if not files:
        return {"status":"unsupported", "detail":(job/"reason.txt").read_text().strip()}
    samples = [run([binary, file], args.timeout, args.reps, parse) for file in files]
    status = samples[0]["status"]
    for sample in samples:
        if sample["status"] not in ("eq", "proved"):
            status = sample["status"]
            break
    return {"status":status, "ms":sum(s.get("ms",0) for s in samples),
            "wall_ms":sum(s["wall_ms"] for s in samples), "rss_mib":max(s["rss_mib"] for s in samples),
            "runs":min(s["runs"] for s in samples), "detail":f"{len(files)} input cases"}


def execute(args):
    jobs = []
    if args.local:
        for name, metadata in json.loads((CQ/"cases.json").read_text()).items():
            jobs.append((name, CQ/name, metadata["group"], metadata["expected"]))
    else:
        for folder in sorted(args.cases.iterdir()):
            name = folder.name
            expected = "failed" if any(x in name for x in ("wrong-", "overwritten-", "missing-", "phase-bug")) else "OK"
            jobs.append((name, folder, "paper", expected))
    rows = []
    for name, folder, group, expected in jobs:
        if args.case and not any(tag in name for tag in args.case):
            continue
        row = {"case":name, "group":group, "expected":expected}
        if args.local:
            job = args.local/name
        else:
            job = folder
            row["inputs"] = len(json.loads((folder/"hq.json").read_text())["probes"])
        if args.autoq:
            command = [args.autoq, "ver", "--slsta-times", "--slsta-sizes",
                       folder/"pre.slsta", folder/"program.qasm", folder/"post.slsta"]
            result = run(command, args.timeout, args.reps, autoq_output)
            if expected == "error" and result["status"] == "error":
                diagnostic = ("Classical bits are unavailable after forget" if name.endswith("read-after-forget")
                              else "unsupported gate: ry(")
                if diagnostic not in result["detail"]:
                    raise ValueError(f"{name}: unexpected diagnostic: {result['detail']}")
            row.update({"autoq_"+k:v for k,v in result.items()})
        if args.hq:
            if not (job/"hq.json").exists():
                result = multi_run(args.hq,job,"hq",args,hq_output)
                row.update({"hq_"+k:v for k,v in result.items()})
            else:
                command = [args.hq, job/"hq.json"]
                if args.guided:
                    command.append("--guided")
                if name.startswith("hqbricks-exact-qpe"):
                    command = [args.hq, "--qpe", name[-1]]
                if name.startswith("hqbricks-teleportation"):
                    command = [args.hq, "--teleportation", name[-1]]
                result = run(command, args.timeout, args.reps, hq_output)
                row.update({"hq_"+k:v for k,v in result.items()})
        if args.irene:
            if not (job/"irene.json").exists():
                result = multi_run(args.irene,job,"irene",args,irene_output)
                row.update({"irene_"+k:v for k,v in result.items()})
            else:
                result = run([args.irene, job/"irene.json"], args.timeout, args.reps, irene_output)
                row.update({"irene_"+k:v for k,v in result.items()})
        rows.append(row)
        fields = list(dict.fromkeys(key for item in rows for key in item))
        with args.results.open("w",newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        print(name, *(str(row.get(tool+"_status","")) for tool in ("autoq","hq","irene")), flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("--cases", type=Path, default=ROOT/"cases")
    for key in ("autoq","hq","irene","local"):
        parser.add_argument("--"+key,type=Path)
    parser.add_argument("--case", action="append")
    parser.add_argument("--guided",action="store_true")
    parser.add_argument("--timeout",type=float,default=60)
    parser.add_argument("--reps",type=int,default=3)
    execute(parser.parse_args())
