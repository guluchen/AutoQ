"""Compare late reduction and shared tails for the same LF-REP n=13 input."""
import argparse
import csv
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile

from prepare_tools import CHANNEL, CQ

sys.path.insert(0, str(CHANNEL))
from irene_run import run_process

BASE = "46e760c0f44dd21e2fd8d3c0fa4338400e5dd17f"
CASE = CQ / "LF-REP/factored-n13-good"


def build_baseline(root, cmake_args):
    repo = CQ.parents[1]
    root.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / "baseline.tar"
        subprocess.run(["git", "archive", "--output", archive, BASE, "CMakeLists.txt", "Doxyfile.in",
                        "cmake", "cli", "include", "src", "unit_tests", "libz3.a", "libz3.so.4.12"],
                       cwd=repo, check=True)
        subprocess.run(["tar", "-xf", archive, "-C", root], check=True)
    subprocess.run(["patch", "-p1", "-i", CQ / "late-reduction.patch"], cwd=root, check=True)
    build = root / "build"
    subprocess.run(["cmake", "-S", root, "-B", build, "-DCMAKE_BUILD_TYPE=Release", *cmake_args], check=True)
    subprocess.run(["cmake", "--build", build, "--target", "autoq", "-j", "4"], check=True)
    return build / "cli/autoq"


def measure(binary, program, output):
    command = [binary, "ver", "--slsta-sizes", CASE / "pre.slsta", program, CASE / "post.slsta"]
    samples = []
    for index in range(3):
        log = output / f"{program.stem}-{index+1}.log"
        limit, code, seconds, rss = run_process(command, 60, log)
        text = log.read_text()
        # Truncated programs still have a stem. The CLI records the size before
        # rejecting the stem-free postcondition, so only the full run can pass.
        if program.name == "program.qasm":
            valid = code == 0 and "verification process [OK]" in text
        else:
            valid = code == 1 and "sLSTA inclusion requires the same classical and quantum dimensions." in text
        if limit or not valid:
            raise RuntimeError(f"LF-REP run failed ({limit or code}): {log}")
        sizes = {phase: (states, transitions) for phase, states, transitions in
                 re.findall(r"SLSTA_SIZE (\w+) states=(\d+) transitions=(\d+)", text)}
        samples.append((sizes, seconds, rss))
    if any(sample[0] != samples[0][0] for sample in samples):
        raise ValueError(f"Unstable graph size for {program}")
    timing = dict(seconds=median(s[1] for s in samples), rss_mib=median(s[2] for s in samples))
    return samples[0][0], timing


def main(args):
    output = args.output.resolve()
    output.mkdir(parents=True)
    baseline = args.baseline.resolve() if args.baseline else build_baseline(output / "baseline", args.cmake_arg)
    full = CASE / "program.qasm"
    text = full.read_text()
    measured = output / "after-measurement.qasm"
    measured.write_text(text[:text.index(";", text.rindex("measure")) + 1] + "\n")
    before = output / "before-forget.qasm"
    before.write_text(text[:text.rindex("forget;")])
    rows = []
    for schedule, binary in (("late", baseline), ("shared", args.autoq.resolve())):
        (output / schedule).mkdir()
        for name, program in [("after_measurement", measured), ("before_forget", before),
                              ("after_execution", full)]:
            sizes, timing = measure(binary, program, output / schedule)
            states, transitions = sizes["after_execution"]
            rows.append(dict(schedule=schedule, checkpoint=name, states=states,
                             transitions=transitions, **timing))
        states, transitions = sizes["before_inclusion"]
        rows.append(dict(schedule=schedule, checkpoint="before_inclusion", states=states,
                         transitions=transitions, **timing))
    with (output / "reduction.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--autoq", type=Path, default=CQ.parents[1] / "build/cli/autoq")
    parser.add_argument("--baseline", type=Path, help="reuse the patched executable from a previous build")
    parser.add_argument("--cmake-arg", action="append", default=[])
    main(parser.parse_args())
