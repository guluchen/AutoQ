"""Run the LF-REP decoder and remove one use of each instruction."""
from pathlib import Path
import csv
import os
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
AUTOQ = Path(os.environ.get("AUTOQ", ROOT / "build/cli/autoq")).resolve()
PROGRAM = (HERE / "program.qasm").read_text()
CASES = (
    ("Original", None, "OK"),
    ("SET", "SET at_least_two, 0;\n", "failed"),
    ("NOT", "NOT use_prefix;\n", "failed"),
    ("COPY", "COPY syndrome[0], prefix[0];\n", "failed"),
    ("AND", "AND at_least_one, term;\n", "failed"),
    ("OR", "OR term, at_least_two;\n", "failed"),
    ("forget", "forget;\n", "shape mismatch"),
)

with TemporaryDirectory(prefix="autoq-rep-ops-") as tmp:
    rows = []
    for operation, line, expected in CASES:
        if line is None:
            prog = HERE / "program.qasm"
        else:
            head, sep, tail = PROGRAM.rpartition(line)
            assert sep
            prog = Path(tmp) / f"without-{operation}.qasm"
            prog.write_text(head + tail)
        result = subprocess.run([AUTOQ, "ver", HERE/"pre.slsta", prog, HERE/"post.slsta"],
                                capture_output=True, text=True, timeout=60)
        output = (result.stdout + result.stderr).strip()
        if result.returncode == 0 and f"verification process [{expected}]" in output:
            verdict = expected
        elif result.returncode == 1 and "requires the same classical and quantum dimensions" in output:
            verdict = "shape mismatch"
        else:
            verdict = "unexpected"
        assert verdict == expected, (operation, output)
        rows.append([operation, verdict, output])
        print(operation, verdict)
    with (HERE/"test-results.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("omitted_instruction", "verdict", "output"))
        writer.writerows(rows)
