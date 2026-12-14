"""Rerun the full ancilla experiment and build its single- and multi-target tables."""

import argparse
from collections import Counter
from math import isfinite
from pathlib import Path
import re
from shutil import which
from statistics import median
from subprocess import CalledProcessError, run

from benchmark_runner import AUTOQ_OPTIONS, MODES, REPOSITORY, SINGLE_DIRTY, load_cases, run_campaign, write_json
from grover_profile import EXAMPLES, run_profiles

GROUPS = (
    ("Grover", "Grover_r1"),
    ("MCX", "Adder", "Bridge GHZ"),
    ("Bridge Phase Error", "Bridge Logic Error", "Reqomp-MCX", "Identity Random Circuit", "Random Circuit"),
)
GROUP_NAMES = ("Grover", "MCX, adder, and GHZ bridge", "Bridge errors, Reqomp-MCX, and random circuits")
STATUS = {"timeout": "TO", "memory_limit": "MEM", "unsupported": "UNSUP",
          "inconclusive": "INC", "error": "ERR"}
LABELS = {"autoq-clean": "AutoQ", "autoq-single": "AutoQ single (gates)",
          "autoq-single-p": "AutoQ single (direct $P$)", "autoq-2m": "AutoQ 2m",
          "qcec": "QCEC", "quokka": r"Quokka\#"}
PHASE_METHODS = (("clean", "autoq-clean", "Clean"),
                 ("dirty", "autoq-single", "Dirty single (gates)"),
                 ("dirty", "autoq-single-p", "Dirty single (direct $P$)"),
                 ("dirty", "autoq-2m", "Dirty 2m"))
COMPARE = [(prop, method) for prop in ("clean", "dirty") for method in MODES[prop]]


def tex(value):
    escaped = {"_": r"\_", "#": r"\#", "%": r"\%", "&": r"\&", "$": r"\$"}
    return "".join(escaped.get(char, char) for char in str(value))


def row(*values):
    return " & ".join(map(str, values)) + r" \\"


def span(width, value, align="c"):
    return rf"\multicolumn{{{width}}}{{{align}}}{{{value}}}"


def tabular(columns, lines):
    return [
        r"\begin{adjustbox}{max width=\linewidth}",
        rf"\begin{{tabular}}{{@{{}}{columns}@{{}}}}",
        r"\toprule", *lines, r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}",
    ]


def table(caption, label, columns, lines):
    return "\n".join([
        r"\begin{table}[!ht]", r"\centering", r"\footnotesize",
        rf"\caption{{{caption}}}", rf"\label{{tab:{label}}}",
        *tabular(columns, lines), r"\end{table}",
    ])


def family(case):
    return "Grover-r1" if case["family"] == "Grover_r1" else case["family"]


def classification(case):
    if case["expected_dirty"] == "SAFE":
        assert case["expected_clean"] == "SAFE"
        return "D"
    return "C" if case["expected_clean"] == "SAFE" else "N"


def size(case):
    mark = r"\textsuperscript{*}" if case["suite"] == "variant" else ""
    return f"{case['total_qubits']:,}{mark}"


def completed(attempts):
    if not attempts:
        return []
    first = attempts[0]
    if first["status"] != "completed" or first["matches_expected"] is not True:
        return []
    return [r for r in attempts if r["status"] == "completed" and r["matches_expected"] is True]


def wall_cell(attempts):
    if not attempts:
        return "---"
    samples = completed(attempts)
    if not samples:
        return status_label(attempts[0])
    return f"{median(r['wall_s'] for r in samples):.6f}"


def status_label(record):
    return "MISMATCH" if record["status"] == "completed" else STATUS[record["status"]]


def phase_cells(attempts):
    samples = completed(attempts)
    if not samples:
        first = attempts[0]
        label = status_label(first)
        if first["status"] == "timeout" and first["last_phase"].get("phase") == "execute":
            label += " (gate execution)"
        return [span(4, label)]
    columns = [
        [sum(leg["setup_s"] for leg in sample["legs"]) for sample in samples],
        [sample["gate_execution_s"] for sample in samples],
        [sample["inclusion_s"] for sample in samples],
    ]
    other = [r["wall_s"] - setup - gates - entail
             for r, setup, gates, entail in zip(samples, *columns)]
    assert min(other) >= 0
    return [f"{median(values):.6f}" for values in [*columns, other]]


def grouped_rows(cases, groups, columns, format_case):
    for family_name in groups:
        members = [case for case in cases if case["family"] == family_name]
        if members:
            yield row(span(columns, r"\textbf{" + tex(family(members[0])) + "}", "l"))
            for case in sorted(members, key=lambda case: case["total_qubits"]):
                yield row(*format_case(case))
            yield r"\addlinespace[2pt]"


def comparison_header(metadata):
    first = len(metadata) + 1
    last_clean = first + len(MODES["clean"]) - 1
    last_dirty = last_clean + len(MODES["dirty"])
    return [
        row(*([""] * len(metadata)), span(len(MODES["clean"]), "Clean"), span(len(MODES["dirty"]), "Dirty")),
        rf"\cmidrule(lr){{{first}-{last_clean}}}\cmidrule(lr){{{last_clean + 1}-{last_dirty}}}",
        row(*metadata, *(LABELS[method] for _, method in COMPARE)),
        r"\midrule",
    ]


def comparison(cases, groups, attempts, caption, label, appendix=False):
    def format_case(case):
        timings = [wall_cell(attempts.get((case["id"], prop, method), ())) for prop, method in COMPARE]
        fields = [size(case), f"{case['gate_count']:,}", tex(case["targets"][0][0]), classification(case)]
        return [tex(family(case)), *fields, *timings] if appendix else [*fields, *timings]

    prefix = ["Family"] if appendix else []
    metadata = [*prefix, "Qubits", "QASM gates", "Target", "Expected"]
    lines = comparison_header(metadata)
    if appendix:
        lines.extend(row(*format_case(case)) for case in cases)
    else:
        lines.extend(grouped_rows(cases, groups, len(metadata) + len(COMPARE), format_case))
    return table(caption, label, ("l" if appendix else "") + "rrlc" + "r" * len(COMPARE), lines)


def phases(cases, groups, attempts, caption, label, appendix=False):
    def format_case(case):
        fields = [size(case)]
        if appendix:
            fields.insert(0, tex(family(case)))
        for prop, method, _ in PHASE_METHODS:
            fields.extend(phase_cells(attempts[case["id"], prop, method]))
        return fields

    metadata = ["Family", "Qubits"] if appendix else ["Qubits"]
    first = len(metadata) + 1
    timing_columns = 4 * len(PHASE_METHODS)
    lines = [
        row(*([""] * len(metadata)), *(span(4, name) for _, _, name in PHASE_METHODS)),
        "".join(rf"\cmidrule(lr){{{start}-{start + 3}}}" for start in range(first, first + timing_columns, 4)),
        row(*metadata, *(["Setup", "Gates", "Entail.", "Other"] * len(PHASE_METHODS))),
        r"\midrule",
    ]
    if appendix:
        lines.extend(row(*format_case(case)) for case in cases)
    else:
        lines.extend(grouped_rows(cases, groups, len(metadata) + timing_columns, format_case))
    return table(caption, label, ("l" if appendix else "") + "r" * (1 + timing_columns), lines)


def grover_tables(profile, case_id, qubits):
    points = profile["cases"][case_id]
    trials = points["trials"]
    checks = (("single", 0, "Single (gates)"), ("single-p", 0, "Single (direct $P$)"),
              ("2m", 0, "2m Z"), ("2m", 1, "2m X"))
    legs = [(label, [sample["legs"][index] for sample in trials[method] if len(sample["legs"]) > index])
            for method, index, label in checks]
    all_pairs = [sample["legs"] for sample in trials["2m"] if sample["status"] == "completed"]
    checkpoint_columns = 3 * len(legs)
    rounds = [
        row("", "", *(span(3, label) for label, _ in legs)),
        "".join(rf"\cmidrule(lr){{{start}-{start + 2}}}" for start in range(3, 3 + checkpoint_columns, 3)),
        row("Checkpoint", "Source gates", *(["States", "Transitions", "Round (ms)"] * len(legs))),
        r"\midrule",
    ]
    for index, gates in enumerate(points["source_gates_at_checkpoints"]):
        fields = ["Before round 1" if index == 0 else index, f"{gates:,}"]
        for _, samples in legs:
            if not samples:
                fields.extend(["---"] * 3)
                continue
            measurements = [sample["checkpoints"][index] for sample in samples]
            shape = {(item["states"], item["transitions"]) for item in measurements}
            assert len(shape) == 1
            states, transitions = shape.pop()
            durations = [item["interval_s"] for item in measurements if item["interval_s"] is not None]
            fields.extend([f"{states:,}", f"{transitions:,}",
                           f"{median(durations) * 1000:.3f}" if durations else "---"])
        rounds.append(row(*fields))

    totals = []
    for _, samples in legs:
        if not samples:
            totals.append(["---"] * 5)
            continue
        records = [sample["leg"] for sample in samples]
        first = records[0]
        totals.append([f"{first['gates']:,}",
                       f"{median(item['gate_execution_s'] for item in records) * 1000:.3f}",
                       f"{first['states']:,}", f"{first['transitions']:,}",
                       f"{median(item['inclusion_s'] for item in records) * 1000:.3f}"])
    if all_pairs:
        totals.append([f"{sum(item['leg']['gates'] for item in all_pairs[0]):,}",
                       f"{median(sum(item['leg']['gate_execution_s'] for item in pair) for pair in all_pairs) * 1000:.3f}",
                       "---", "---",
                       f"{median(sum(item['leg']['inclusion_s'] for item in pair) for pair in all_pairs) * 1000:.3f}"])
    else:
        totals.append(["---"] * 5)
    metrics = ("Executed gates", "Gate execution (ms)", "Final states", "Final transitions", "Entailment (ms)")
    final = [row("Metric", *(label for label, _ in legs), "2m total"), r"\midrule",
             *(row(metric, *values) for metric, values in zip(metrics, zip(*totals), strict=True))]
    return [
        table(f"Grover ({qubits} qubits), checkpoints for dirty verification.",
              f"grover-{qubits}-rounds", "l" + "r" * (1 + checkpoint_columns), rounds),
        table(f"Grover ({qubits} qubits), gate and entailment totals per check.",
              f"grover-{qubits}-entailment", "l" + "r" * len(totals), final),
    ]


def single_target_document(cases, attempts, profile, metadata):
    originals = [case for case in cases if case["suite"] == "original"]
    variants = {case["original_id"]: case for case in cases if case["suite"] == "variant"}
    use_supported = [variants.get(case["id"], case) for case in originals]
    changed = [case for case in originals if case["id"] in variants]
    changed.sort(key=lambda case: (GROUPS[-1].index(case["family"]), case["total_qubits"]))
    cohorts = Counter(map(classification, originals))
    qcec_note = ""
    if "qcec" not in metadata["skipped_methods"]:
        qcec_note = f"QCEC {tex(metadata['qcec_version'])} uses the serial setting and a phase-sensitive check. "
    sections = [r"""\documentclass[10pt,a4paper]{article}
\usepackage[landscape,margin=1.55cm]{geometry}
\usepackage{adjustbox}
\usepackage{booktabs}
\usepackage{hyperref}
\hypersetup{hidelinks,pdftitle={Single-target ancilla safety benchmarks}}
\setlength{\parindent}{0pt}
\setlength{\parskip}{4pt}
\setlength{\tabcolsep}{3pt}
\setlength{\belowcaptionskip}{5pt}
\setlength{\textfloatsep}{8pt}
\setlength{\floatsep}{8pt}
\setlength{\intextsep}{7pt}
\renewcommand{\arraystretch}{1.08}
\begin{document}
{\LARGE\bfseries Single-target ancilla safety benchmarks}\par
\medskip
""", rf"""\textbf{{Inputs.}} Each case uses the artifact's single published target.
The supported-gate suite uses {len(originals) - len(variants)} originals and {len(variants)} gate variants.
The same circuits are used across tools. A superscript asterisk marks a variant.

\textbf{{Expected classification.}} D means dirty-safe and therefore clean-safe.
C means clean-safe only. N means neither. The original suite has {cohorts['D']} D, {cohorts['C']} C, and {cohorts['N']} N targets.

\textbf{{Cross-tool measurements.}} Each attempt uses a {metadata['timeout_s']:g}-second wall deadline and
a {metadata['rss_kib'] / 1024**2:g} GiB sampled process-tree RSS limit. AutoQ uses SWTA with automatic qubit ordering.
Both single-check variants use one entailment on the same qubit order. The gates variant decomposes the cyclic shifts
$P$ and $P^\dagger$ into gates; the direct $P$ variant applies both shifts directly to the SWTA.
{qcec_note}Coverage uses the first attempt. A dash in a tool column means the tool was not run.
Per-case times are medians of the completed attempts with the expected result.
""", r"""TO denotes timeout, MEM denotes the memory limit, and UNSUP denotes an unsupported operation.
INC denotes an inconclusive check, ERR a tool error, and MISMATCH a verdict differing from the expected result.

\textbf{Source.} \href{https://doi.org/10.1007/978-3-032-32537-2_16}{Formal Verification of Quantum Ancilla Safety, CAV 2026}.
\href{https://github.com/veriq-toolkit/Ancilla-Safety/tree/dfbc52645fe7381be66392661740e2be3425a4a9}{Artifact commit \texttt{dfbc526}}.
"""]
    if metadata["smoke"]:
        sections.append(r"\textbf{Smoke run.} This report covers a reduced set of circuits and repetition counts.")
    coverage_columns = []
    for prop, method in COMPARE:
        if method in metadata["skipped_methods"]:
            coverage_columns.append(["---"] * (len(STATUS) + 3))
            continue
        original_first = [attempts[case["id"], prop, method][0] for case in originals]
        supported_first = [attempts[case["id"], prop, method][0] for case in use_supported]
        correct = lambda records: sum(r["status"] == "completed" and r["matches_expected"] is True for r in records)
        statuses = Counter(r["status"] for r in supported_first)
        coverage_columns.append([f"{correct(original_first)}/{len(originals)}",
                                 f"{correct(supported_first)}/{len(use_supported)}",
                                 *(statuses[key] for key in STATUS),
                                 sum(r["matches_expected"] is False for r in supported_first)])
    metrics = ("Original", "Supported gates", *STATUS.values(), "Mismatch")
    coverage = comparison_header(["Result"])
    coverage.extend(row(metric, *values) for metric, values in zip(metrics, zip(*coverage_columns), strict=True))
    sections.append(table("Coverage by property and tool. Failure counts apply to the supported-gate suite.",
                          "coverage", "l" + "r" * len(COMPARE), coverage))

    for index, (groups, name) in enumerate(zip(GROUPS, GROUP_NAMES), 1):
        sections.extend([r"\clearpage",
                         r"\section*{Cross-tool comparison}" if index == 1 else "",
                         comparison(use_supported, groups, attempts, f"{name}. End-to-end time in seconds.",
                                    f"cross-tool-{index}")])

    phase_intro = r"""\section*{AutoQ time by phase}
Setup comprises specification construction, qubit ordering, and SWTA initialization.
Gates is the execution phase, including the selector wrapper and any direct shifts. Entailment is same-color inclusion.
Other includes process startup, input loading and wrapping, statistics, and teardown.
For 2m, each phase sums the Z and X legs within an attempt.
Each method has four columns showing the median time per phase across successful attempts.
"""
    for index, (groups, name) in enumerate(zip(GROUPS, GROUP_NAMES), 1):
        sections.extend([r"\clearpage", phase_intro if index == 1 else "",
                         phases(use_supported, groups, attempts, f"{name}. AutoQ phase time in seconds.",
                                f"autoq-phase-{index}")])

    sections.extend([r"\clearpage", r"\section*{Original circuits with measured gate variants}",
                     comparison(changed, GROUPS[-1], attempts, "Original files. End-to-end time in seconds.",
                                "original-cross-tool", appendix=True),
                     phases(changed, GROUPS[-1], attempts, "Original files. AutoQ phase time in seconds.",
                            "original-phases", appendix=True)])

    for case_id in EXAMPLES:
        qubits = next(case["total_qubits"] for case in cases if case["id"] == case_id)
        sections.extend([r"\clearpage", rf"\section*{{Grover round profile ({qubits} qubits)}}",
                         r"""Dirty target \texttt{anc[0]}. Checkpoints are immediately before the next oracle compute and after the last source gate.
Round time is wall time between consecutive checkpoints and includes checkpoint emission overhead.
Times are medians of the available checkpoint measurements.
The end-of-circuit SWTA counts below include the verification wrapper. Each direct shift counts as one executed operation.
Each leg performs its entailment after its last gate.
""", f"The profiler scheduled {profile['trials_per_method']} measured attempts per method. A dash shows an unavailable measurement.",
                         *grover_tables(profile, case_id, qubits)])
    sections.append(r"\end{document}")
    return "\n\n".join(sections) + "\n"


def large_dirty_table(cases, attempts):
    lines = [
        row("", "", "", "", "", *(span(2, LABELS[method]) for method in SINGLE_DIRTY), ""),
        r"\cmidrule(lr){6-7}\cmidrule(lr){8-9}",
        row("Workload", "Qubits", "Dirty", "Clean", "Expected", "Wall", "Gates", "Wall", "Gates", "Wall speedup"),
        r"\midrule",
    ]
    for case in cases:
        if case["suite"] != "large_dirty":
            continue
        cells, walls = [], []
        for method in SINGLE_DIRTY:
            series = attempts[case["id"], "dirty", method]
            samples = completed(series)
            cells.append(wall_cell(series))
            cells.append(f"{median(r['gate_execution_s'] for r in samples):.6f}" if samples else "---")
            walls.append(median(r["wall_s"] for r in samples) if samples else None)
        decomposed, direct = walls
        speedup = f"{decomposed / direct:.2f}x" if decomposed is not None and direct else "---"
        expected = "Safe" if case["expected_dirty"] == "SAFE" else "Unsafe"
        lines.append(row(tex(family(case)), case["total_qubits"], len(case["targets"]), len(case["clean"]),
                         expected, *cells, speedup))
    return table("Synthetic workloads with larger dirty sets. Times are in seconds.",
                 "large-dirty", "lrrrlrrrrr", lines)


def multi_target_section(cases, attempts, metadata, heading):
    autoq_grover = cases[0]["family"] == "AutoQ Grover"
    subheader = ["Circuit", "Qubits", "Register size", "Targets"]
    header = [""] * len(subheader)
    rules = []
    for method in MODES["dirty"]:
        if method in AUTOQ_OPTIONS:
            first = len(subheader) + 1
            header.append(span(2, LABELS[method]))
            subheader.extend(("Wall", "Entailment"))
            rules.append(rf"\cmidrule(lr){{{first}-{first + 1}}}")
        else:
            header.append(LABELS[method])
            subheader.append("Wall")
    columns = "l" + "r" * (len(subheader) - 1)
    lines = [row(*header), "".join(rules), row(*subheader), r"\midrule"]
    failure_notes = []
    previous = None
    for case in cases:
        qubits, targets = case["total_qubits"], len(case["targets"])
        group = case["original_id"]
        if group != previous:
            if previous is not None:
                lines.append(r"\addlinespace[5pt]")
            width = case.get("register_size")
            if width is None:
                width = re.search(r"^qreg anc\[(\d+)\];", Path(case["path"]).read_text(), re.MULTILINE)[1]
            identity = [tex(case.get("label", family(case))), f"{qubits:,}", width]
            previous = group
        else:
            identity = ["", "", ""]
        cells = []
        for method in MODES["dirty"]:
            series = attempts.get((case["id"], "dirty", method), ())
            cells.append(wall_cell(series))
            if method in AUTOQ_OPTIONS:
                measured = completed(series)
                cells.append(f"{median(r['inclusion_s'] for r in measured):.6f}" if measured else "---")
            if series and series[0]["status"] != "completed" and not autoq_grover:
                first = series[0]
                failure_notes.append(f"{LABELS[method]} on {qubits:,}-qubit {tex(family(case))} "
                                     f"with {targets} targets returned {status_label(first)} after reporting "
                                     f"{first['completed_legs']} of {first['expected_legs']} checks.")
        lines.append(row(*identity, targets, *cells))
    return "\n".join([
        r"{\LARGE\bfseries Multi-target dirty ancilla verification}\par",
        rf"{{\large {heading}}}\par",
        ("Each repaired AutoQ Grover circuit checks all of its work wires as dirty."
         if autoq_grover else "Each case checks the first 2, 4, or 8 wires in the ancilla register."),
        f"The resource limits are {metadata['timeout_s']:g} seconds and "
        f"{metadata['rss_kib'] / 1024**2:g} GiB sampled process-tree RSS per attempt.",
        r"\begin{center}", *tabular(columns, lines), r"\end{center}",
        r"""\textbf{Times in seconds.} Wall time is end-to-end. Each AutoQ single variant uses one entailment.
The gates and direct $P$ variants use the same qubit order and differ only in how they apply $P$ and $P^\dagger$.
AutoQ 2m uses a Z and an X check per target and sums their entailment times.
Numeric cells indicate the expected verdict. A dash in a Wall column means the tool was not run.
TO denotes timeout, MEM denotes the memory limit,
UNSUP denotes an unsupported operation, INC denotes an inconclusive check, and ERR denotes a tool error.
MISMATCH denotes a completed check with an unexpected verdict.""",
        (r"The raw \texttt{attempts.jsonl} and logs record the last phase and number of completed checks."
         if autoq_grover else " ".join(failure_notes)),
    ])


def multi_target_document(cases, attempts, metadata):
    multi = [case for case in cases if case["suite"] == "multi_target"]
    panels = (
        ("MCX and Adder benchmarks", [case for case in multi if case["family"] in ("MCX", "Adder")]),
        ("Grover benchmarks", [case for case in multi if case["family"] in ("Grover", "Grover_r1")]),
        ("AutoQ Grover with all work wires dirty", [case for case in multi if case["family"] == "AutoQ Grover"]),
    )
    preamble = r"""\documentclass[11pt,a4paper]{article}
\usepackage[landscape,margin=1.7cm]{geometry}
\usepackage{adjustbox}
\usepackage{booktabs}
\setlength{\parindent}{0pt}
\setlength{\parskip}{7pt}
\setlength{\tabcolsep}{6pt}
\renewcommand{\arraystretch}{1.26}
\pagestyle{empty}
\begin{document}
"""
    sections = [multi_target_section(group, attempts, metadata, heading) for heading, group in panels if group]
    if any(case["suite"] == "large_dirty" for case in cases):
        sections.append("\n".join([
            r"\section*{Larger dirty ancilla sets}",
            r"""Both columns measure the full single-entailment check on the same qubit order.
Gates is execution time, including the wrapper and shifts. Wall speedup is gates-variant wall time
divided by direct-variant wall time. The counts refer to the source circuit, before adding verification wires.
In both MCX workloads one additional selected wire is checked as clean and the listed dirty wires are checked together.""",
            large_dirty_table(cases, attempts),
        ]))
    return preamble + "\n\\clearpage\n".join(sections) + "\n\\end{document}\n"


def grover_range(value):
    match = re.fullmatch(r"([0-9]{1,2}):([0-9]{1,2})", value)
    if match:
        first, last = map(int, match.groups())
        if 3 <= first <= last <= 21:
            return first, last
    raise argparse.ArgumentTypeError("expected FIRST:LAST within 03:21")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--autoq", type=Path, default=REPOSITORY / "build/cli/autoq")
    parser.add_argument("--quokka", type=Path, help="Quokka# source directory (defaults to the installed Python package)")
    parser.add_argument("--gpmc", type=Path, help="GPMC solver for Quokka# (defaults to gpmc on PATH)")
    parser.add_argument("--output-dir", type=Path, default=REPOSITORY / "build/ancilla-benchmark-tables")
    parser.add_argument("--timeout", type=float, help="seconds per attempt (default: 180, AutoQ Grover: 600, smoke: 5)")
    parser.add_argument("--memory-gib", type=float, default=12)
    parser.add_argument("--repetitions", type=int, help="maximum repetitions (default: 3, smoke: 1)")
    parser.add_argument("--smoke", action="store_true", help="use a reduced suite")
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument("--multi-target-only", action="store_true", help="run only CAV multi-target and larger-set cases")
    suite.add_argument("--autoq-grover", nargs="?", const=(4, 17), type=grover_range, metavar="FIRST:LAST",
                       help="compare tools on the repaired AutoQ Grover series (default range: 04:17)")
    parser.add_argument("--resume", action="store_true", help="reuse completed attempts in the named output directory")
    parser.add_argument("--pdf", action="store_true", help="compile the generated tables with Tectonic")
    args = parser.parse_args()
    if args.gpmc is None and (gpmc := which("gpmc")):
        args.gpmc = Path(gpmc)
    for name in ("autoq", "quokka", "gpmc", "output_dir"):
        if (path := getattr(args, name)) is not None:
            setattr(args, name, path.resolve())
    if args.timeout is None:
        args.timeout = 5 if args.smoke else 600 if args.autoq_grover is not None else 180
    if args.repetitions is None:
        args.repetitions = 1 if args.smoke else 3
    if not (isfinite(args.timeout) and args.timeout > 0 and isfinite(args.memory_gib) and args.memory_gib > 0
            and args.repetitions >= 1):
        parser.error("timeout, memory, and repetitions must be positive")
    args.memory_kib = max(1, int(args.memory_gib * 1024**2))
    if args.pdf and not which("tectonic"):
        parser.error("--pdf requires tectonic on PATH")
    profile_errors = 0
    try:
        cases = load_cases(args.smoke, multi_target_only=args.multi_target_only, autoq_grover=args.autoq_grover)
        attempts, metadata = run_campaign(args, cases)
        documents = {}
        if not args.multi_target_only and args.autoq_grover is None:
            profile = run_profiles(args, cases, attempts)
            profile_errors = sum(sample["status"] == "error" for case in profile["cases"].values()
                                 for trials in case["trials"].values() for sample in trials)
            documents["ancilla-benchmark-tables.tex"] = single_target_document(cases, attempts, profile, metadata)
        documents["multi-target-ancilla-table.tex"] = multi_target_document(cases, attempts, metadata)
        for filename, document in documents.items():
            path = args.output_dir / filename
            path.write_text(document, encoding="utf-8")
            if args.pdf:
                run(["tectonic", "--untrusted", filename], cwd=args.output_dir, check=True)
            print(path)
    except (ValueError, OSError, CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
    results = [record for series in attempts.values() for record in series]
    counts = Counter(record["status"] for record in results)
    mismatches = sum(record["matches_expected"] is False for record in results)
    write_json(args.output_dir / "summary.json", {"attempts": len(results), "status": dict(counts),
                                                  "mismatches": mismatches, "profile_errors": profile_errors})
    print(f"{len(results)} benchmark attempts, {mismatches} verdict mismatches, {profile_errors} profile errors")
    if counts["error"] or mismatches or profile_errors:
        parser.exit(1, "The reports contain errors or unexpected results. See the output directory for details.\n")


if __name__ == "__main__":
    main()
