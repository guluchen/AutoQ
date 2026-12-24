"""Run the loop-free CQ experiments and save fresh measurements in a new directory."""
import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import sys

from prepare_tools import CHANNEL, CQ, HQ, IRENE, NATIVE

REPO = CQ.parents[1]


def run(script, *args):
    subprocess.run([sys.executable, script, *args], check=True)


def native(output, autoq, hq, irene, smoke):
    output.mkdir()
    jobs = output / "local"
    run(NATIVE / "local.py", jobs)
    runner = NATIVE / "run_native.py"
    paper = ["--autoq", autoq, "--hq", hq]
    family = ["--autoq", autoq, "--hq", hq, "--irene", irene, "--local", jobs]
    if smoke:
        run(runner, output / "paper.csv", *paper, "--case", "teleportation-identity",
            "--case", "teleportation-missing-phase-correction", "--reps", "1")
        run(runner, output / "families.csv", *family, "--case", "LF-GHZ/n8-good",
            "--case", "LF-GHZ/n8-omit-X", "--reps", "1")
        return
    run(runner, output / "paper.csv", *paper, "--reps", "5")
    run(runner, output / "families.csv", *family)
    run(runner, output / "guided.csv", "--local", jobs, "--hq", hq, "--case", "LF-GHZ", "--guided")
    run(runner, output / "paper-guided.csv", "--hq", hq, "--case", "dynamic-ghz", "--guided", "--reps", "5")
    run(NATIVE / "report.py", output)


def channel(output, benchmarks, irene, lower, hq, autoq, smoke):
    output.mkdir()
    suites = [
        ("hybrid-qasm", "openqasm3-programs", []),
        ("qubit-reuse", "qubit-reuse", []),
        ("caqr", "caqr", ["--case", "bv-n10", "--case", "cc-n10"]),
    ]
    if smoke:
        suites = [("hybrid-qasm", "openqasm3-programs",
                   ["--case", "teleportation-identity", "--case", "teleportation-missing-phase-correction"])]
    merge = []
    for name, directory, filters in suites:
        manifest = benchmarks / directory / "manifest.toml"
        folder = output / name
        run(CHANNEL / "irene_run.py", irene, manifest, folder / "irene", *filters)
        for tool, worker in [("hqbricks", hq), ("autoq", autoq)]:
            run(CHANNEL / "compare.py", tool, worker, lower, manifest, folder / tool, *filters)
        merge.extend(["--suite", name, *(folder / tool / (tool + ".csv")
                       for tool in ("irene", "hqbricks", "autoq"))])
    run(CHANNEL / "merge.py", output / "results.csv", *merge)
    with (output / "results.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != (2 if smoke else 39):
        raise ValueError(f"Unexpected channel case count: {len(rows)}")
    if smoke and any(not row[tool+"_verdict"] for row in rows for tool in ("autoq", "hqbricks", "irene")):
        raise ValueError("Missing channel smoke-test verdict")


def check_smoke(output):
    for name in ("paper", "families"):
        with (output / (name + ".csv")).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len(rows) != 2:
            raise ValueError(f"Unexpected {name} smoke-test case count: {len(rows)}")
        for row in rows:
            if row["autoq_status"] != row["expected"] or row["hq_status"] not in ("proved", "no-proof"):
                raise ValueError(f"Unexpected native result: {row['case']}")
            if name == "families" and row["irene_status"] != ("eq" if row["expected"] == "OK" else "neq"):
                raise ValueError(f"Unexpected IRENE result: {row['case']}")


def main(args):
    output = args.output.resolve()
    cli = args.build.resolve() / "cli"
    autoq = cli / "autoq"
    output.mkdir(parents=True)
    if args.suite == "autoq":
        for name, extra in [("families", ["--local", output]), ("paper", ["--reps", "5"])]:
            run(NATIVE / "run_native.py", output / (name + ".csv"), "--autoq", autoq, *extra)
            with (output / (name + ".csv")).open(newline="") as stream:
                for row in csv.DictReader(stream):
                    if row["autoq_status"] not in (row["expected"], "timeout", "memory_limit"):
                        raise ValueError(f"Unexpected AutoQ result: {row['case']}")
        return
    tools = args.tools.resolve()
    for directory, (_, revision) in [("irene", IRENE), ("hqbricks", HQ)]:
        if (tools / directory / "upstream-revision").read_text().strip() != revision:
            raise ValueError(f"Wrong {directory} revision")
    for solver in ("bitwuzla", "cvc5"):
        if not shutil.which(solver):
            raise SystemExit(f"Missing solver on PATH: {solver}")
    rust = tools / "irene/target/release"
    irene = rust / "irene-experiment-worker"
    hq = tools / "hqbricks/_build/default/example"
    if args.suite in ("all", "native", "smoke"):
        native(output / "native", autoq, hq / "native_hq.exe", irene, args.suite == "smoke")
        if args.suite == "smoke":
            check_smoke(output / "native")
    if args.suite in ("all", "channel", "smoke"):
        channel(output / "channel", tools / "irene/benchmarks", irene, rust / "autoq-irene-lower",
                hq / "autoq_hqbricks_worlds.exe", cli / "autoq-worlds", args.suite == "smoke")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for this run")
    parser.add_argument("--suite", choices=("all", "autoq", "native", "channel", "smoke"), default="all")
    parser.add_argument("--build", type=Path, default=REPO / "build")
    parser.add_argument("--tools", type=Path, default=REPO / "build/cq-tools")
    main(parser.parse_args())
